import asyncio
import logging
import os
import threading
from collections.abc import Awaitable, Callable
from concurrent.futures import Future, ThreadPoolExecutor
from typing import cast

import nostr_sdk as ns

from forenzo.core.network.constants import (
    BLOCKING_POOL_MAX_SIZE,
    BLOCKING_POOL_MIN_SIZE,
    BLOCKING_POOL_RESERVED_CPUS,
    BLOCKING_POOL_THREAD_PREFIX,
    NETWORK_THREAD_NAME,
    SHUTDOWN_TIMEOUT_S,
)
from forenzo.core.shared.cancellation import CancelToken

_log = logging.getLogger(__name__)


class _NetworkHost:
    def __init__(self) -> None:
        self.loop = asyncio.new_event_loop()
        self.pool = ThreadPoolExecutor(_pick_blocking_pool_size(), thread_name_prefix=BLOCKING_POOL_THREAD_PREFIX)
        self.loop.set_default_executor(self.pool)
        self.thread = threading.Thread(target=self.loop.run_forever, name=NETWORK_THREAD_NAME, daemon=True)


_host: _NetworkHost | None = None


def start_network_host() -> None:
    global _host
    host = _NetworkHost()
    # NOTE: uniffi_set_event_loop is process-global and also routes every async nostr-sdk call to this loop,
    # so all nostr-sdk work must run here (it also makes async callbacks such as AdmitPolicy work).
    # The binding annotates BaseEventLoop; new_event_loop() is typed AbstractEventLoop but is a BaseEventLoop at runtime.
    ns.uniffi_set_event_loop(cast("asyncio.BaseEventLoop", host.loop))
    host.thread.start()
    _host = host


def submit_network_work[T](make_coroutine: Callable[[], Awaitable[T]], token: CancelToken | None = None) -> Future[T | None]:
    return asyncio.run_coroutine_threadsafe(_run_network_work(make_coroutine, token), _require_network_host().loop)


async def run_blocking_network_call[T](call: Callable[[], T], gate: asyncio.Semaphore | None = None) -> T:
    if gate is None:
        return await asyncio.to_thread(call)
    async with gate:
        return await asyncio.to_thread(call)


def shutdown_network_host() -> None:
    global _host
    host, _host = _host, None
    if host is None:
        return
    try:
        asyncio.run_coroutine_threadsafe(_cancel_network_work(), host.loop).result(SHUTDOWN_TIMEOUT_S)
    except TimeoutError:
        _log.warning("network work did not stop within %.1fs", SHUTDOWN_TIMEOUT_S)
    host.loop.call_soon_threadsafe(host.loop.stop)
    host.thread.join(SHUTDOWN_TIMEOUT_S)
    host.pool.shutdown(wait=False, cancel_futures=True)


async def _run_network_work[T](make_coroutine: Callable[[], Awaitable[T]], token: CancelToken | None) -> T | None:
    if token is not None:
        token.attach_to_current_task()
    try:
        return await make_coroutine()
    except asyncio.CancelledError:
        return None


async def _cancel_network_work() -> None:
    current = asyncio.current_task()
    tasks = [task for task in asyncio.all_tasks() if task is not current]
    for task in tasks:
        task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)


def _require_network_host() -> _NetworkHost:
    if _host is None:
        raise RuntimeError("network host is not running")
    return _host


def _pick_blocking_pool_size() -> int:
    available = (os.cpu_count() or 1) - BLOCKING_POOL_RESERVED_CPUS
    return max(BLOCKING_POOL_MIN_SIZE, min(BLOCKING_POOL_MAX_SIZE, available))
