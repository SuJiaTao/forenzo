import asyncio
import http.client
import urllib.request
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import nostr_sdk as ns

from forenzo.core.directory.crawler.constants import LIST_TAG_NAMES, NIP11_ACCEPT, NIP11_MAX_BYTES, TIMEOUT_REASON, TRANSIENT_MARKERS
from forenzo.core.directory.crawler.url import normalize_relay_url
from forenzo.core.directory.model import ListKind, ListPage, RejectReason, RelayInfo, RelayList, RelayUrl
from forenzo.core.directory.rejection import classify_relay_rejection


class RelayReader:
    def __init__(self, client: ns.Client, url: RelayUrl) -> None:
        self._client = client
        self._url = url
        self._auth_challenged = False

    @property
    def auth_challenged(self) -> bool:
        return self._auth_challenged

    async def connect_to_relay(self, timeout_s: float) -> str | None:
        try:
            async with asyncio.timeout(timeout_s):
                await self._client.add_relay(ns.RelayUrl.parse(self._url))
                output = await self._client.try_connect()
        except TimeoutError:
            return TIMEOUT_REASON
        except ns.NostrSdkError.Generic as exc:
            return str(exc)
        return next(iter(output.failed.values()), None)

    async def watch_for_auth_challenge(self, stream: ns.ClientNotificationStream) -> None:
        while (notification := await stream.next()) is not None:
            if isinstance(notification, ns.ClientNotification.MESSAGE) and notification.message.as_enum().is_auth():
                self._auth_challenged = True
                return

    async def fetch_relay_list_page(self, until: int | None, limit: int, timeout_s: float) -> ListPage:
        query = ns.Filter().kinds([ns.Kind(kind) for kind in ListKind]).limit(limit)
        if until is not None:
            query = query.until(ns.Timestamp.from_secs(until))
        events, error = await self.fetch_event_page(query, timeout_s)
        return _build_list_page(events, error)

    async def fetch_event_page(self, query: ns.Filter, timeout_s: float) -> tuple[list[ns.Event], str | None]:
        events: list[ns.Event] = []
        try:
            async with asyncio.timeout(timeout_s):
                error = await self._collect_relay_events(query, events)
        except TimeoutError:
            error = TIMEOUT_REASON
        except ns.NostrSdkError.Generic as exc:
            error = str(exc)
        return events, error

    async def _collect_relay_events(self, query: ns.Filter, events: list[ns.Event]) -> str | None:
        stream = await self._client.stream_events(ns.ReqTarget.single(ns.RelayUrl.parse(self._url), [query]))
        error: str | None = None
        while (item := await stream.next()) is not None:
            if item.event is not None:
                events.append(item.event)
            if item.error is not None:
                error = item.error
        return error


@asynccontextmanager
async def open_relay_reader(url: RelayUrl) -> AsyncGenerator[RelayReader]:
    client = ns.Client()
    reader = RelayReader(client, url)
    watcher = asyncio.create_task(reader.watch_for_auth_challenge(client.notifications()))
    try:
        yield reader
    finally:
        watcher.cancel()
        await client.shutdown()
        await asyncio.gather(watcher, return_exceptions=True)


async def fetch_relay_info(url: RelayUrl, timeout_s: float) -> RelayInfo | None:
    return await asyncio.to_thread(_request_relay_info, url, timeout_s)


def is_transient_error(error: str) -> bool:
    rejection = classify_relay_rejection(error)
    if rejection is not None:
        return rejection is RejectReason.RATE_LIMITED
    lowered = error.lower()
    return any(marker in lowered for marker in TRANSIENT_MARKERS)


def _build_list_page(events: list[ns.Event], error: str | None) -> ListPage:
    return ListPage(
        event_ids=frozenset(event.id().to_hex() for event in events),
        lists=tuple(relay_list for event in events if (relay_list := _parse_relay_list(event)) is not None),
        oldest=min((event.created_at().as_secs() for event in events), default=None),
        error=error,
    )


def _parse_relay_list(event: ns.Event) -> RelayList | None:
    try:
        kind = ListKind(event.kind().as_u16())
    except ValueError:
        return None
    tag_name = LIST_TAG_NAMES[kind]
    raw = (values[1] for tag in event.tags() if len(values := tag.to_vec()) > 1 and values[0] == tag_name)
    urls = tuple(dict.fromkeys(url for value in raw if (url := normalize_relay_url(value)) is not None))
    return RelayList(event_id=event.id().to_hex(), author=event.author().to_hex(), kind=kind, urls=urls)


def _request_relay_info(url: RelayUrl, timeout_s: float) -> RelayInfo | None:
    request = urllib.request.Request(url.replace("ws", "http", 1), headers={"Accept": NIP11_ACCEPT})  # noqa: S310
    try:
        with urllib.request.urlopen(request, timeout=timeout_s) as response:  # noqa: S310
            raw_json = response.read(NIP11_MAX_BYTES).decode()
        document = ns.RelayInformationDocument.from_json(raw_json)
    except (OSError, ValueError, http.client.HTTPException, ns.NostrSdkError.Generic):
        return None
    limitation = document.limitation()
    return RelayInfo(
        name=document.name(),
        software=document.software(),
        supported_nips=tuple(document.supported_nips() or ()),
        auth_required=bool(limitation and limitation.auth_required),
        payment_required=bool(limitation and limitation.payment_required),
        restricted_writes=bool(limitation and limitation.restricted_writes),
        min_pow_difficulty=(limitation.min_pow_difficulty if limitation else None) or 0,
        raw_json=raw_json,
    )
