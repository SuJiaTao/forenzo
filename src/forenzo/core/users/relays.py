from forenzo.core.content.parse import parse_event_view
from forenzo.core.directory.crawler.constants import LIST_TAG_NAMES
from forenzo.core.directory.crawler.url import normalize_relay_url
from forenzo.core.directory.model import ListKind, RelayUrl
from forenzo.core.users.constants import (
    DM_LABEL,
    INBOX_LABEL,
    OUTBOX_LABEL,
    READ_MARKER,
    RELAY_OVERFLOW_TEXT,
    RELAY_ROW_LIMIT,
    RELAY_ROW_SEPARATOR,
    WRITE_MARKER,
)


def read_relay_list_rows(relay_list_jsons: dict[int, str]) -> tuple[tuple[str, str], ...]:
    outbox, inbox = _read_marked_relay_urls(relay_list_jsons.get(ListKind.RELAY_LIST))
    direct = _read_tagged_relay_urls(relay_list_jsons.get(ListKind.DM_RELAY_LIST), LIST_TAG_NAMES[ListKind.DM_RELAY_LIST])
    rows = ((OUTBOX_LABEL, outbox), (INBOX_LABEL, inbox), (DM_LABEL, direct))
    return tuple((label, _format_relay_row(urls)) for label, urls in rows if urls)


def _read_marked_relay_urls(raw_json: str | None) -> tuple[list[RelayUrl], list[RelayUrl]]:
    outbox: list[RelayUrl] = []
    inbox: list[RelayUrl] = []
    tag_name = LIST_TAG_NAMES[ListKind.RELAY_LIST]
    for tag in parse_event_view(raw_json).tags if raw_json else ():
        if len(tag) > 1 and tag[0] == tag_name and (url := normalize_relay_url(tag[1])) is not None:
            marker = tag[2] if len(tag) > 2 else ""
            if marker != READ_MARKER and url not in outbox:
                outbox.append(url)
            if marker != WRITE_MARKER and url not in inbox:
                inbox.append(url)
    return outbox, inbox


def _read_tagged_relay_urls(raw_json: str | None, tag_name: str) -> list[RelayUrl]:
    tags = parse_event_view(raw_json).tags if raw_json else ()
    urls = (url for tag in tags if len(tag) > 1 and tag[0] == tag_name and (url := normalize_relay_url(tag[1])) is not None)
    return list(dict.fromkeys(urls))


def _format_relay_row(urls: list[RelayUrl]) -> str:
    shown = RELAY_ROW_SEPARATOR.join(urls[:RELAY_ROW_LIMIT])
    hidden = len(urls) - RELAY_ROW_LIMIT
    return f"{shown}{RELAY_ROW_SEPARATOR}{RELAY_OVERFLOW_TEXT.format(count=hidden)}" if hidden > 0 else shown
