from forenzo.core.events.parse import parse_event_view
from forenzo.core.relays.crawler.constants import LIST_TAG_NAMES
from forenzo.core.relays.crawler.url import normalize_relay_url
from forenzo.core.relays.model import ListKind, RelayUrl
from forenzo.core.users.constants import DM_LABEL, INBOX_LABEL, OUTBOX_LABEL, READ_MARKER, WRITE_MARKER


def read_relay_list_urls(relay_list_jsons: dict[int, str]) -> tuple[tuple[str, list[RelayUrl]], ...]:
    outbox, inbox = _read_marked_relay_urls(relay_list_jsons.get(ListKind.RELAY_LIST))
    direct = _read_tagged_relay_urls(relay_list_jsons.get(ListKind.DM_RELAY_LIST), LIST_TAG_NAMES[ListKind.DM_RELAY_LIST])
    rows = ((OUTBOX_LABEL, outbox), (INBOX_LABEL, inbox), (DM_LABEL, direct))
    return tuple((label, urls) for label, urls in rows if urls)


def read_outbox_relay_urls(relay_list_jsons: dict[int, str]) -> list[RelayUrl]:
    return _read_marked_relay_urls(relay_list_jsons.get(ListKind.RELAY_LIST))[0]


def read_inbox_relay_urls(relay_list_jsons: dict[int, str]) -> list[RelayUrl]:
    return _read_marked_relay_urls(relay_list_jsons.get(ListKind.RELAY_LIST))[1]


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
