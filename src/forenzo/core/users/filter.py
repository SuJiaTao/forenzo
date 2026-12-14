from collections.abc import Callable, Iterable

from forenzo.core.events.format import format_npub
from forenzo.core.events.parse import parse_event_view
from forenzo.core.relays.crawler.url import extract_host
from forenzo.core.relays.model import RelayUrl
from forenzo.core.shared.constants import BARE_FILTER_CATEGORY
from forenzo.core.shared.keys import PubkeyHex
from forenzo.core.users.constants import (
    CONTENT_FILTER_CATEGORY,
    INBOX_FILTER_CATEGORY,
    JSON_FILTER_CATEGORY,
    NAME_FILTER_CATEGORY,
    NPUB_FILTER_CATEGORY,
    OUTBOX_FILTER_CATEGORY,
    SEEN_FILTER_CATEGORY,
    TAGS_FILTER_CATEGORY,
)
from forenzo.core.users.model import UserRecord
from forenzo.core.users.profile import read_display_name, read_profile_summary
from forenzo.core.users.relay_lists import read_inbox_relay_urls, read_outbox_relay_urls

type RelayNameFinder = Callable[[RelayUrl], str | None]


def build_user_filter_fields(record: UserRecord, find_relay_name: RelayNameFinder) -> dict[str, str]:
    name = read_display_name(record.profile_json)
    summary = read_profile_summary(record.profile_json)
    content = "\n".join((summary.about, *(f"{label} {value}" for label, value in summary.fields)))
    npub = _build_npub_filter_text(record.pubkey)
    fields = {
        BARE_FILTER_CATEGORY: f"{name}\n{content}\n{npub}",
        NAME_FILTER_CATEGORY: name,
        CONTENT_FILTER_CATEGORY: content,
        OUTBOX_FILTER_CATEGORY: _build_relay_filter_text(read_outbox_relay_urls(record.relay_list_jsons), find_relay_name),
        INBOX_FILTER_CATEGORY: _build_relay_filter_text(read_inbox_relay_urls(record.relay_list_jsons), find_relay_name),
        SEEN_FILTER_CATEGORY: _build_relay_filter_text(record.relay_urls, find_relay_name),
        TAGS_FILTER_CATEGORY: "\n".join(" ".join(tag) for tag in parse_event_view(record.profile_json).tags),
        JSON_FILTER_CATEGORY: "\n".join((record.profile_json, *record.relay_list_jsons.values())),
        NPUB_FILTER_CATEGORY: npub,
    }
    return {category: text.lower() for category, text in fields.items()}


def build_unresolved_filter_fields(pubkey: PubkeyHex) -> dict[str, str]:
    npub = _build_npub_filter_text(pubkey)
    return {BARE_FILTER_CATEGORY: npub, NPUB_FILTER_CATEGORY: npub}


def _build_npub_filter_text(pubkey: PubkeyHex) -> str:
    return f"{format_npub(pubkey)} {pubkey}"


def _build_relay_filter_text(urls: Iterable[RelayUrl], find_relay_name: RelayNameFinder) -> str:
    return "\n".join(f"{extract_host(url)} {find_relay_name(url) or ''}" for url in urls)
