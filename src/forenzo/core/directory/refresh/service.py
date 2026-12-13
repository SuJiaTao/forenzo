import asyncio
import contextlib
import logging
import time
from collections.abc import Iterator, Mapping
from concurrent.futures import Future
from functools import partial

from forenzo.core.directory.model import RelayRecord, RelayUrl, RelayVerdict
from forenzo.core.directory.refresh.constants import BATCH_SIZE, FLUSH_INTERVAL_S, GROWTH_WINDOW_S, SERVICE_IDLE_S
from forenzo.core.directory.refresh.model import RefreshConfig, RefreshSettings, RefreshUpdateCallback
from forenzo.core.directory.refresh.refresh import (
    build_drain_refresh_config,
    build_explore_refresh_config,
    build_health_refresh_config,
    build_seed_refresh_config,
    load_relay_records,
    run_refresh_batch,
)
from forenzo.core.directory.refresh.settings import load_refresh_settings
from forenzo.core.directory.store.lease import acquire_relay_store_write_lease
from forenzo.core.directory.store.paths import resolve_directory_database_path
from forenzo.core.directory.store.writer import open_relay_record_writer
from forenzo.core.directory.usability import build_default_usability_rules, classify_relay_usability
from forenzo.core.network.host import submit_network_work
from forenzo.core.settings.store import resolve_settings_database_path
from forenzo.core.shared.cancellation import CancelToken

_log = logging.getLogger(__name__)


def start_relay_service(on_refresh_update: RefreshUpdateCallback, token: CancelToken) -> Future[None]:
    return submit_network_work(partial(run_relay_service, on_refresh_update, token), token)


async def run_relay_service(on_refresh_update: RefreshUpdateCallback, token: CancelToken) -> None:
    directory_path = resolve_directory_database_path()
    settings_path = resolve_settings_database_path()
    stopping = asyncio.Event()
    token.add_soft_cancel_callback(stopping.set)
    with acquire_relay_store_write_lease(directory_path), open_relay_record_writer(directory_path, BATCH_SIZE, FLUSH_INTERVAL_S) as writer:
        records = load_relay_records(directory_path)
        window_start, window_available = time.monotonic(), count_available_relays(records)
        _log.info("relay service started: %d known relays, %d available", len(records), window_available)
        while not stopping.is_set():
            if time.monotonic() - window_start >= GROWTH_WINDOW_S:
                window_start, window_available = time.monotonic(), count_available_relays(records)
            config = pick_service_batch(records, load_refresh_settings(settings_path), window_available, int(time.time()))
            if config is None:
                with contextlib.suppress(TimeoutError):
                    async with asyncio.timeout(SERVICE_IDLE_S):
                        await stopping.wait()
            else:
                await run_refresh_batch(config, records, writer, on_refresh_update, token)
    _log.info("relay service stopped")


def pick_service_batch(records: Mapping[RelayUrl, RelayRecord], settings: RefreshSettings, window_available: int, now: int) -> RefreshConfig | None:
    available = count_available_relays(records)
    for config in _list_service_batches(settings, available, window_available):
        if config.plan.select_refresh_seeds(records, now):
            return config
    return None


def count_available_relays(records: Mapping[RelayUrl, RelayRecord]) -> int:
    rules = build_default_usability_rules()
    return sum(classify_relay_usability(record, rules) is RelayVerdict.AVAILABLE for record in records.values())


def _list_service_batches(settings: RefreshSettings, available: int, window_available: int) -> Iterator[RefreshConfig]:
    yield build_health_refresh_config(settings, settings.health_batch_size)
    yield build_drain_refresh_config(settings, settings.drain_batch_size)
    if available < settings.base_relays:
        yield build_seed_refresh_config(settings)
    elif available < settings.max_relays and available - window_available < settings.growth_per_hour:
        yield build_explore_refresh_config(settings)
        yield build_seed_refresh_config(settings)
