import asyncio
import contextlib
import logging
import time
from collections import Counter
from collections.abc import Iterator, Mapping
from concurrent.futures import Future
from dataclasses import replace
from functools import partial

from forenzo.core.network.host import submit_network_work
from forenzo.core.relays.model import RelayRecord, RelayUrl, RelayVerdict
from forenzo.core.relays.persistence.lease import acquire_relay_database_write_lease
from forenzo.core.relays.persistence.paths import resolve_relay_database_path
from forenzo.core.relays.persistence.writer import open_relay_record_writer
from forenzo.core.relays.service.batch import (
    build_drain_refresh_config,
    build_explore_refresh_config,
    build_health_refresh_config,
    build_seed_refresh_config,
    load_relay_records,
    run_refresh_batch,
)
from forenzo.core.relays.service.constants import BATCH_SIZE, FLUSH_INTERVAL_S, GROWTH_WINDOW_S, SERVICE_IDLE_S
from forenzo.core.relays.service.model import (
    GrowthState,
    RefreshConfig,
    RefreshSettings,
    RefreshUpdateCallback,
    ServiceActivity,
    ServiceStatus,
    ServiceStatusCallback,
)
from forenzo.core.relays.service.settings import load_refresh_settings
from forenzo.core.relays.usability import build_default_usability_rules, classify_relay_usability
from forenzo.core.settings.database import resolve_settings_database_path
from forenzo.core.shared.cancellation import CancelToken

_log = logging.getLogger(__name__)


def start_relay_service(on_refresh_update: RefreshUpdateCallback, on_service_status: ServiceStatusCallback, token: CancelToken) -> Future[None]:
    return submit_network_work(partial(run_relay_service, on_refresh_update, on_service_status, token), token)


async def run_relay_service(on_refresh_update: RefreshUpdateCallback, on_service_status: ServiceStatusCallback, token: CancelToken) -> None:
    database_path = resolve_relay_database_path()
    settings_path = resolve_settings_database_path()
    stopping = asyncio.Event()
    token.add_soft_cancel_callback(stopping.set)
    with acquire_relay_database_write_lease(database_path), open_relay_record_writer(database_path, BATCH_SIZE, FLUSH_INTERVAL_S) as writer:
        records = load_relay_records(database_path)
        _log.info("relay service started: %d known relays", len(records))
        while not stopping.is_set():
            verdicts = count_relay_verdicts(records)
            available = verdicts[RelayVerdict.AVAILABLE]
            settings = load_refresh_settings(settings_path)
            state = pick_growth_state(settings, available)
            now = int(time.time())
            activity, config = pick_service_batch(records, settings, state, count_recent_relay_growth(records, now), now)
            on_service_status(ServiceStatus(state, activity, available, verdicts[RelayVerdict.PENDING], len(records)))
            if config is not None:
                try:
                    await run_refresh_batch(config, records, writer, on_refresh_update, token)
                    continue
                except ExceptionGroup:
                    _log.exception("relay service batch failed, retrying after %.0f s", SERVICE_IDLE_S)
            with contextlib.suppress(TimeoutError):
                async with asyncio.timeout(SERVICE_IDLE_S):
                    await stopping.wait()
    _log.info("relay service stopped")


def pick_service_batch(
    records: Mapping[RelayUrl, RelayRecord], settings: RefreshSettings, state: GrowthState, growth: int, now: int
) -> tuple[ServiceActivity, RefreshConfig | None]:
    for activity, config in _list_service_batches(settings, state, growth):
        if config.plan.select_refresh_seeds(records, now):
            return activity, config
    return ServiceActivity.IDLE, None


def pick_growth_state(settings: RefreshSettings, available: int) -> GrowthState:
    if available < settings.base_relays:
        return GrowthState.FILL
    return GrowthState.GROW if available < settings.max_relays else GrowthState.HOLD


def count_relay_verdicts(records: Mapping[RelayUrl, RelayRecord]) -> Counter[RelayVerdict]:
    rules = build_default_usability_rules()
    return Counter(classify_relay_usability(record, rules) for record in records.values())


def count_recent_relay_growth(records: Mapping[RelayUrl, RelayRecord], now: int) -> int:
    since = now - GROWTH_WINDOW_S
    return sum(1 for record in records.values() if record.first_seen_at >= since)


def _list_service_batches(settings: RefreshSettings, state: GrowthState, growth: int) -> Iterator[tuple[ServiceActivity, RefreshConfig]]:
    yield ServiceActivity.HEALTH, build_health_refresh_config(settings, settings.health_batch_size)
    yield ServiceActivity.DRAIN, build_drain_refresh_config(settings, settings.drain_batch_size)
    if state is GrowthState.FILL:
        yield ServiceActivity.SEED, build_seed_refresh_config(settings)
    elif state is GrowthState.GROW and growth < settings.growth_per_hour:
        remaining = settings.growth_per_hour - growth
        yield ServiceActivity.EXPLORE, _limit_new_relay_goal(build_explore_refresh_config(settings), remaining)
        yield ServiceActivity.SEED, _limit_new_relay_goal(build_seed_refresh_config(settings), remaining)


def _limit_new_relay_goal(config: RefreshConfig, remaining: int) -> RefreshConfig:
    goal = remaining if config.new_relay_goal is None else min(config.new_relay_goal, remaining)
    return replace(config, new_relay_goal=goal)
