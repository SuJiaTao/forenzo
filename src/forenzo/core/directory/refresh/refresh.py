import logging
import time
from concurrent.futures import Future, ThreadPoolExecutor
from contextlib import aclosing
from functools import partial
from pathlib import Path

from forenzo.core.directory.crawler.crawl import build_default_config, crawl_relays
from forenzo.core.directory.crawler.url import normalize_relay_url
from forenzo.core.directory.model import RelayRecord, RelayUrl
from forenzo.core.directory.records import apply_crawl_event_to_records
from forenzo.core.directory.refresh.constants import BATCH_SIZE, BOOTSTRAP_SEEDS, FLUSH_INTERVAL_S, RESUME_UNCHECKED, STALE_AFTER_S
from forenzo.core.directory.refresh.goals import build_refresh_stop_predicate
from forenzo.core.directory.refresh.model import RefreshConfig, RefreshPlan, RefreshUpdate, RefreshUpdateCallback
from forenzo.core.directory.refresh.plans import StalePlan, SweepPlan
from forenzo.core.directory.store.lease import acquire_relay_store_write_lease
from forenzo.core.directory.store.paths import resolve_directory_database_path
from forenzo.core.directory.store.relay_store import open_relay_store
from forenzo.core.directory.store.writer import open_relay_record_writer
from forenzo.core.shared.cancellation import CancelToken, run_until_cancelled

_log = logging.getLogger(__name__)


def build_default_sweep_plan() -> SweepPlan:
    seeds = tuple(url for raw in BOOTSTRAP_SEEDS if (url := normalize_relay_url(raw)) is not None)
    return SweepPlan(bootstrap_seeds=seeds, resume_unchecked=RESUME_UNCHECKED)


def build_default_stale_plan() -> StalePlan:
    return StalePlan(stale_after_s=STALE_AFTER_S)


def build_default_refresh_config(plan: RefreshPlan) -> RefreshConfig:
    return RefreshConfig(
        plan=plan,
        crawl=build_default_config(),
        new_relay_goal=None,
        ok_relay_goal=None,
        time_budget_s=None,
        batch_size=BATCH_SIZE,
        flush_interval_s=FLUSH_INTERVAL_S,
        database_path=resolve_directory_database_path(),
    )


def start_relay_directory_refresh(config: RefreshConfig, on_refresh_update: RefreshUpdateCallback, token: CancelToken) -> Future[None]:
    executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="relay-refresh")
    future = executor.submit(run_until_cancelled, partial(refresh_relay_directory, config, on_refresh_update, token), token)
    executor.shutdown(wait=False)
    return future


async def refresh_relay_directory(config: RefreshConfig, on_refresh_update: RefreshUpdateCallback, token: CancelToken) -> None:
    with acquire_relay_store_write_lease(config.database_path):
        records = _load_relay_records(config.database_path)
        seeds = config.plan.select_refresh_seeds(records, int(time.time()))
        should_stop = build_refresh_stop_predicate(config, frozenset(records))
        _log.info("refresh with %s: %d known relays, %d seeds", type(config.plan).__name__, len(records), len(seeds))
        with open_relay_record_writer(config.database_path, config.batch_size, config.flush_interval_s) as writer:
            async with aclosing(crawl_relays(config.crawl, seeds, config.plan.max_depth, should_stop, token)) as events:
                async for event in events:
                    record = apply_crawl_event_to_records(records, event, int(time.time()))
                    if record is not None:
                        writer.submit_relay_record(record)
                    on_refresh_update(RefreshUpdate(event, record))


def _load_relay_records(path: Path) -> dict[RelayUrl, RelayRecord]:
    with open_relay_store(path) as store:
        return store.load_relay_records()
