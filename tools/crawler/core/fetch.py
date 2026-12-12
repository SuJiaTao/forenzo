import asyncio
import http.client
import urllib.request

import nostr_sdk as ns

from tools.crawler.core.constants import LIST_TAG_NAMES, NIP11_ACCEPT, NIP11_MAX_BYTES, TIMEOUT_REASON, TRANSIENT_MARKERS
from tools.crawler.core.model import ListFetch, RelayList
from tools.crawler.core.url import normalize_relay_url
from tools.crawler.shared.model import FetchStatus, ListKind, RelayInfo, RelayUrl


async def fetch_relay_lists(url: RelayUrl, timeout_s: float, truncate: int) -> ListFetch:
    events: list[ns.Event] = []
    client = ns.Client()
    try:
        async with asyncio.timeout(timeout_s):
            error = await _collect_list_events(client, url, events)
    except TimeoutError:
        error = TIMEOUT_REASON
    except ns.NostrSdkError.Generic as exc:
        error = str(exc)
    finally:
        await client.shutdown()
    return _build_list_fetch(events, error, truncate)


async def fetch_relay_info(url: RelayUrl, timeout_s: float) -> RelayInfo | None:
    return await asyncio.to_thread(_request_relay_info, url, timeout_s)


async def _collect_list_events(client: ns.Client, url: RelayUrl, events: list[ns.Event]) -> str | None:
    relay_url = ns.RelayUrl.parse(url)
    await client.add_relay(relay_url)
    output = await client.try_connect()
    if output.failed:
        return next(iter(output.failed.values()))
    query = ns.Filter().kinds([ns.Kind(kind) for kind in ListKind])
    stream = await client.stream_events(ns.ReqTarget.single(relay_url, [query]))
    error: str | None = None
    while (item := await stream.next()) is not None:
        if item.event is not None:
            events.append(item.event)
        if item.error is not None:
            error = item.error
    return error


def _build_list_fetch(events: list[ns.Event], error: str | None, truncate: int) -> ListFetch:
    lists = tuple(relay_list for event in events if (relay_list := _parse_relay_list(event, truncate)) is not None)
    if error is None:
        return ListFetch(FetchStatus.OK, lists, len(events), None)
    if events:
        return ListFetch(FetchStatus.PARTIAL, lists, len(events), error)
    status = FetchStatus.GAVE_UP if _is_transient_error(error) else FetchStatus.REFUSED
    return ListFetch(status, (), 0, error)


def _parse_relay_list(event: ns.Event, truncate: int) -> RelayList | None:
    try:
        kind = ListKind(event.kind().as_u16())
    except ValueError:
        return None
    tag_name = LIST_TAG_NAMES[kind]
    raw = (values[1] for tag in event.tags() if len(values := tag.to_vec()) > 1 and values[0] == tag_name)
    urls = tuple(dict.fromkeys(url for value in raw if (url := normalize_relay_url(value)) is not None))
    return RelayList(author=event.author().to_hex(), kind=kind, urls=urls[:truncate], original_count=len(urls))


def _is_transient_error(error: str) -> bool:
    lowered = error.lower()
    return any(marker in lowered for marker in TRANSIENT_MARKERS)


def _request_relay_info(url: RelayUrl, timeout_s: float) -> RelayInfo | None:
    request = urllib.request.Request(url.replace("ws", "http", 1), headers={"Accept": NIP11_ACCEPT})  # noqa: S310
    try:
        with urllib.request.urlopen(request, timeout=timeout_s) as response:  # noqa: S310
            document = ns.RelayInformationDocument.from_json(response.read(NIP11_MAX_BYTES).decode())
    except (OSError, ValueError, http.client.HTTPException, ns.NostrSdkError.Generic):
        return None
    limitation = document.limitation()
    return RelayInfo(
        name=document.name(),
        software=document.software(),
        supported_nips=tuple(document.supported_nips() or ()),
        auth_required=bool(limitation and limitation.auth_required),
        payment_required=bool(limitation and limitation.payment_required),
    )
