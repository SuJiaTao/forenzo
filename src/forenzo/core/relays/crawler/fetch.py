import http.client
from functools import partial

import nostr_sdk as ns

from forenzo.core.network.host import run_blocking_network_call
from forenzo.core.network.http import RefusedFetchError, fetch_http_body, is_fetchable_http_url
from forenzo.core.network.model import HttpFetchLimits
from forenzo.core.network.relay_reader import RelayReader
from forenzo.core.relays.crawler.constants import LIST_TAG_NAMES, NIP11_HEADERS, NIP11_MAX_BYTES, NIP11_MAX_REDIRECTS, TRANSIENT_MARKERS
from forenzo.core.relays.crawler.url import normalize_relay_url
from forenzo.core.relays.model import ListKind, ListPage, RejectReason, RelayInfo, RelayList, RelayUrl
from forenzo.core.relays.rejection import classify_relay_rejection
from forenzo.core.shared.keys import read_event_id_hex, read_pubkey_hex


async def fetch_relay_list_page(reader: RelayReader, until: int | None, limit: int, timeout_s: float) -> ListPage:
    query = ns.Filter().kinds([ns.Kind(kind) for kind in ListKind]).limit(limit)
    if until is not None:
        query = query.until(ns.Timestamp.from_secs(until))
    events, error = await reader.fetch_event_page(query, timeout_s)
    return _build_list_page(events, error)


async def fetch_relay_info(url: RelayUrl, timeout_s: float) -> RelayInfo | None:
    return await run_blocking_network_call(partial(_request_relay_info, url, timeout_s))


def is_transient_error(error: str) -> bool:
    rejection = classify_relay_rejection(error)
    if rejection is not None:
        return rejection is RejectReason.RATE_LIMITED
    lowered = error.lower()
    return any(marker in lowered for marker in TRANSIENT_MARKERS)


def _build_list_page(events: list[ns.Event], error: str | None) -> ListPage:
    return ListPage(
        event_ids=frozenset(read_event_id_hex(event.id()) for event in events),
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
    return RelayList(event_id=read_event_id_hex(event.id()), author=read_pubkey_hex(event.author()), kind=kind, urls=urls)


def _request_relay_info(url: RelayUrl, timeout_s: float) -> RelayInfo | None:
    limits = HttpFetchLimits(NIP11_MAX_BYTES, NIP11_MAX_REDIRECTS, timeout_s, timeout_s)
    try:
        raw_json = fetch_http_body(url.replace("ws", "http", 1), NIP11_HEADERS, limits, is_fetchable_http_url).decode()
        document = ns.RelayInformationDocument.from_json(raw_json)
    except (OSError, ValueError, http.client.HTTPException, RefusedFetchError, ns.NostrSdkError.Generic):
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
