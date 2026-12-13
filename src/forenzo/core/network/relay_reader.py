import asyncio
import logging
import time
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import cast, override

import nostr_sdk as ns

from forenzo.core.network.callback_loop import ensure_callback_loop
from forenzo.core.network.constants import FILTER_LOG_MAX_CHARS, RELAY_RECONNECT, TIMEOUT_REASON, UNEXPECTED_RELAY_REASON

_log = logging.getLogger(__name__)


class _SingleRelayAdmitPolicy(ns.AdmitPolicy):
    def __init__(self, url: ns.RelayUrl) -> None:
        self._url = url

    @override
    async def admit_connection(self, relay_url: ns.RelayUrl) -> ns.AdmitStatus | None:
        if relay_url == self._url:
            return ns.AdmitStatus.success()
        _log.warning("blocked unexpected connection to %s (client for %s)", relay_url, self._url)
        return ns.AdmitStatus.rejected(UNEXPECTED_RELAY_REASON)

    @override
    async def admit_event(self, relay_url: ns.RelayUrl, subscription_id: str, event: ns.Event) -> ns.AdmitStatus | None:
        return ns.AdmitStatus.success()


class RelayReader:
    def __init__(self, client: ns.Client, url: ns.RelayUrl) -> None:
        self._client = client
        self._url = url
        self._auth_challenged = False

    @property
    def auth_challenged(self) -> bool:
        return self._auth_challenged

    async def connect_to_relay(self, timeout_s: float) -> str | None:
        started = time.monotonic()
        try:
            async with asyncio.timeout(timeout_s):
                await self._client.add_relay(self._url, opts=ns.RelayOptions().reconnect(RELAY_RECONNECT))
                output = await self._client.try_connect()
            error = next(iter(output.failed.values()), None)
        except TimeoutError:
            error = TIMEOUT_REASON
        except ns.NostrSdkError.Generic as exc:
            error = str(exc)
        _log.debug("connect %s: %s in %.2fs", self._url, error or "ok", time.monotonic() - started)
        return error

    async def watch_for_auth_challenge(self, stream: ns.ClientNotificationStream) -> None:
        while (notification := await stream.next()) is not None:
            if isinstance(notification, ns.ClientNotification.MESSAGE) and notification.message.as_enum().is_auth():
                self._auth_challenged = True
                return

    async def fetch_event_page(self, query: ns.Filter, timeout_s: float) -> tuple[list[ns.Event], str | None]:
        started = time.monotonic()
        events: list[ns.Event] = []
        try:
            async with asyncio.timeout(timeout_s):
                error = await self._collect_relay_events(query, events)
        except TimeoutError:
            error = TIMEOUT_REASON
        except ns.NostrSdkError.Generic as exc:
            error = str(exc)
        _log.debug(
            "fetch %s %s: %d events, %s in %.2fs",
            self._url,
            query.as_json()[:FILTER_LOG_MAX_CHARS],
            len(events),
            error or "ok",
            time.monotonic() - started,
        )
        return events, error

    async def _collect_relay_events(self, query: ns.Filter, events: list[ns.Event]) -> str | None:
        stream = await self._client.stream_events(ns.ReqTarget.single(self._url, [query]))
        error: str | None = None
        while (item := await stream.next()) is not None:
            if item.event is not None:
                events.append(item.event)
            if item.error is not None:
                error = item.error
        return error


@asynccontextmanager
async def open_relay_reader(url: str) -> AsyncGenerator[RelayReader]:
    ensure_callback_loop()
    relay_url = ns.RelayUrl.parse(url)
    client = (
        ns.ClientBuilder()
        .admit_policy(_SingleRelayAdmitPolicy(relay_url))
        .sleep_when_idle(cast("ns.SleepWhenIdle", ns.SleepWhenIdle.DISABLED()))
        .build()
    )
    reader = RelayReader(client, relay_url)
    watcher = asyncio.create_task(reader.watch_for_auth_challenge(client.notifications()))
    try:
        yield reader
    finally:
        watcher.cancel()
        await client.shutdown()
        await asyncio.gather(watcher, return_exceptions=True)
