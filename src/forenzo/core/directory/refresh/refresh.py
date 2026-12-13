import logging
import time
from concurrent.futures import Future
from contextlib import aclosing
from dataclasses import replace
from functools import partial
from pathlib import Path

from forenzo.core.directory.crawler.crawl import build_default_config, crawl_relays
from forenzo.core.directory.crawler.url import normalize_relay_url
from forenzo.core.directory.model import CrawlConfig, RelayRecord, RelayUrl
from forenzo.core.directory.records import apply_crawl_event_to_records
from forenzo.core.directory.refresh.constants import (
    BATCH_SIZE,
    BOOTSTRAP_SEEDS,
    FLUSH_INTERVAL_S,
    PERCENT,
)
from forenzo.core.directory.refresh.goals import build_refresh_stop_predicate
from forenzo.core.directory.refresh.model import RefreshConfig, RefreshPlan, RefreshSettings, RefreshUpdate, RefreshUpdateCallback
from forenzo.core.directory.refresh.plans import DrainPlan, FrontierPlan, HealthPlan, SeedPlan
from forenzo.core.directory.store.lease import acquire_relay_store_write_lease
from forenzo.core.directory.store.paths import resolve_directory_database_path
from forenzo.core.directory.store.relay_store import open_relay_store
from forenzo.core.directory.store.writer import RelayRecordWriter, open_relay_record_writer
from forenzo.core.directory.usability import build_default_usability_rules
from forenzo.core.network.host import submit_network_work
from forenzo.core.shared.cancellation import CancelToken

_log = logging.getLogger(__name__)


def build_seed_refresh_config(settings: RefreshSettings) -> RefreshConfig:
    seeds = tuple(url for raw in BOOTSTRAP_SEEDS if (url := normalize_relay_url(raw)) is not None)
    plan = SeedPlan(bootstrap_seeds=seeds, sample_size=settings.seed_sample_size, rules=build_default_usability_rules())
    return _build_refresh_config(plan, _build_timed_crawl_config(settings), settings.seed_new_relay_goal)


def build_drain_refresh_config(settings: RefreshSettings, limit: int | None = None) -> RefreshConfig:
    return _build_refresh_config(DrainPlan(rules=build_default_usability_rules(), limit=limit), _build_check_only_crawl_config(settings), None)


def build_health_refresh_config(settings: RefreshSettings, limit: int | None = None) -> RefreshConfig:
    plan = HealthPlan(
        core_depth=settings.core_depth,
        core_recheck_s=settings.core_recheck_s,
        other_recheck_s=settings.other_recheck_s,
        unusable_recheck_s=settings.unusable_recheck_s,
        rules=build_default_usability_rules(),
        limit=limit,
    )
    return _build_refresh_config(plan, _build_check_only_crawl_config(settings), None)


def build_explore_refresh_config(settings: RefreshSettings) -> RefreshConfig:
    depth_bias = settings.depth_bias_percent / PERCENT
    plan = FrontierPlan(sample_size=settings.seed_sample_size, depth_bias=depth_bias, rules=build_default_usability_rules())
    return _build_refresh_config(plan, _build_timed_crawl_config(settings), settings.explore_new_relay_goal)


def _build_timed_crawl_config(settings: RefreshSettings) -> CrawlConfig:
    return replace(
        build_default_config(),
        connect_timeout_s=settings.connect_timeout_s,
        page_timeout_s=settings.page_timeout_s,
        nip11_timeout_s=settings.nip11_timeout_s,
    )


def _build_check_only_crawl_config(settings: RefreshSettings) -> CrawlConfig:
    return replace(_build_timed_crawl_config(settings), max_pages_per_relay=settings.check_pages_per_relay, workers=settings.check_workers)


def _build_refresh_config(plan: RefreshPlan, crawl: CrawlConfig, new_relay_goal: int | None) -> RefreshConfig:
    return RefreshConfig(
        plan=plan,
        crawl=crawl,
        new_relay_goal=new_relay_goal,
        ok_relay_goal=None,
        time_budget_s=None,
        batch_size=BATCH_SIZE,
        flush_interval_s=FLUSH_INTERVAL_S,
        database_path=resolve_directory_database_path(),
    )


def start_relay_directory_refresh(config: RefreshConfig, on_refresh_update: RefreshUpdateCallback, token: CancelToken) -> Future[None]:
    return submit_network_work(partial(refresh_relay_directory, config, on_refresh_update, token), token)


async def refresh_relay_directory(config: RefreshConfig, on_refresh_update: RefreshUpdateCallback, token: CancelToken) -> None:
    with acquire_relay_store_write_lease(config.database_path):
        records = load_relay_records(config.database_path)
        with open_relay_record_writer(config.database_path, config.batch_size, config.flush_interval_s) as writer:
            await run_refresh_batch(config, records, writer, on_refresh_update, token)


async def run_refresh_batch(
    config: RefreshConfig,
    records: dict[RelayUrl, RelayRecord],
    writer: RelayRecordWriter,
    on_refresh_update: RefreshUpdateCallback,
    token: CancelToken,
) -> None:
    seeds = config.plan.select_refresh_seeds(records, int(time.time()))
    should_stop = build_refresh_stop_predicate(config, frozenset(records))
    _log.info("refresh with %s: %d known relays, %d seeds", type(config.plan).__name__, len(records), len(seeds))
    async with aclosing(crawl_relays(config.crawl, seeds, config.plan.max_hops, should_stop, token)) as events:
        async for event in events:
            record = apply_crawl_event_to_records(records, event, int(time.time()))
            if record is not None:
                writer.submit_relay_record(record)
            on_refresh_update(RefreshUpdate(event, record))


def load_relay_records(path: Path) -> dict[RelayUrl, RelayRecord]:
    with open_relay_store(path) as store:
        return store.load_relay_records()
