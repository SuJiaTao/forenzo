import json
import logging
import time
from typing import cast, override

import nostr_sdk as ns

from forenzo.core.network.relay_reader import RelayReader
from forenzo.core.relays.model import CrawlConfig, ListKind, RelayUrl
from forenzo.core.sampler.constants import (
    EVENTS_PER_RELAY,
    FOLLOWUP_AUTHOR_CHUNK,
    FOLLOWUP_KINDS,
    NOTE_KIND,
    NOTES_PER_RELAY,
    PROFILE_KIND,
    SAMPLE_KINDS,
    SAMPLE_WINDOW_S,
)
from forenzo.core.sampler.model import SampleStrategy, SlotWaiter
from forenzo.core.shared.keys import PubkeyHex, read_pubkey_hex

_log = logging.getLogger(__name__)


class EventSampleStrategy(SampleStrategy):
    def __init__(self, kinds: tuple[int, ...], window_s: int, page_size: int, page_timeout_s: float) -> None:
        self._query = _build_recent_filter(kinds, window_s, page_size)
        self._page_timeout_s = page_timeout_s

    @property
    @override
    def followup_urls(self) -> tuple[RelayUrl, ...]:
        return ()

    @override
    async def fetch_relay_samples(self, url: RelayUrl, reader: RelayReader, wait_for_slot: SlotWaiter) -> tuple[list[ns.Event], str | None]:
        await wait_for_slot()
        return await reader.fetch_event_page(self._query, self._page_timeout_s)

    @override
    async def fetch_followup_samples(self, url: RelayUrl, reader: RelayReader, wait_for_slot: SlotWaiter) -> tuple[list[ns.Event], str | None]:
        return [], None

    @override
    def read_sample_key(self, event: ns.Event) -> str:
        return event.id().to_hex()


class UserSampleStrategy(SampleStrategy):
    def __init__(self, window_s: int, page_size: int, page_timeout_s: float, followup_urls: tuple[RelayUrl, ...]) -> None:
        self._note_query = _build_recent_filter((NOTE_KIND,), window_s, page_size)
        self._page_timeout_s = page_timeout_s
        self._followup_urls = followup_urls
        self._seen_authors: dict[PubkeyHex, ns.PublicKey] = {}
        self._profiled_authors: set[PubkeyHex] = set()
        self._listed_authors: set[PubkeyHex] = set()
        self._bot_authors: set[PubkeyHex] = set()

    @property
    @override
    def followup_urls(self) -> tuple[RelayUrl, ...]:
        return self._followup_urls

    @override
    async def fetch_relay_samples(self, url: RelayUrl, reader: RelayReader, wait_for_slot: SlotWaiter) -> tuple[list[ns.Event], str | None]:
        await wait_for_slot()
        notes, note_error = await reader.fetch_event_page(self._note_query, self._page_timeout_s)
        authors = {read_pubkey_hex(note.author()): note.author() for note in notes}
        if not authors:
            return [], note_error
        self._seen_authors.update(authors)
        await wait_for_slot()
        profile_query = ns.Filter().kinds([ns.Kind(PROFILE_KIND)]).authors(list(authors.values()))
        profiles, profile_error = await reader.fetch_event_page(profile_query, self._page_timeout_s)
        newest = _select_newest_profiles(profiles)
        resolved = self._record_author_profiles(newest)
        unresolved = len(authors.keys() - {read_pubkey_hex(profile.author()) for profile in newest})
        relay_lists: list[ns.Event] = []
        if resolved:
            await wait_for_slot()
            list_query = ns.Filter().kinds([ns.Kind(kind) for kind in ListKind]).authors([profile.author() for profile in resolved])
            list_events, _ = await reader.fetch_event_page(list_query, self._page_timeout_s)
            relay_lists = _select_newest_relay_lists(list_events)
        self._record_author_relay_lists(relay_lists)
        _log.info(
            "%s: %d authors, %d unresolved, %d declared bots, %d relay lists",
            url,
            len(authors),
            unresolved,
            len(newest) - len(resolved),
            len(relay_lists),
        )
        return resolved + relay_lists, profile_error or note_error

    @override
    async def fetch_followup_samples(self, url: RelayUrl, reader: RelayReader, wait_for_slot: SlotWaiter) -> tuple[list[ns.Event], str | None]:
        missing = self._find_missing_authors()
        events: list[ns.Event] = []
        error: str | None = None
        for start in range(0, len(missing), FOLLOWUP_AUTHOR_CHUNK):
            chunk = missing[start : start + FOLLOWUP_AUTHOR_CHUNK]
            await wait_for_slot()
            query = ns.Filter().kinds([ns.Kind(kind) for kind in FOLLOWUP_KINDS]).authors(chunk).limit(len(chunk) * len(FOLLOWUP_KINDS))
            page, error = await reader.fetch_event_page(query, self._page_timeout_s)
            events.extend(page)
            if error is not None:
                break
        resolved = self._record_author_profiles(_select_newest_profiles([event for event in events if event.kind().as_u16() == PROFILE_KIND]))
        relay_lists = _select_newest_relay_lists([event for event in events if event.kind().as_u16() != PROFILE_KIND])
        self._record_author_relay_lists(relay_lists)
        _log.info("%s: %d missing authors, %d profiles, %d relay lists recovered", url, len(missing), len(resolved), len(relay_lists))
        return resolved + relay_lists, error

    def _record_author_profiles(self, profiles: list[ns.Event]) -> list[ns.Event]:
        resolved: list[ns.Event] = []
        for profile in profiles:
            author = read_pubkey_hex(profile.author())
            self._profiled_authors.add(author)
            if _read_profile_object(profile).get("bot") is True:
                self._bot_authors.add(author)
            else:
                resolved.append(profile)
        return resolved

    def _record_author_relay_lists(self, relay_lists: list[ns.Event]) -> None:
        self._listed_authors.update(read_pubkey_hex(event.author()) for event in relay_lists if event.kind().as_u16() == ListKind.RELAY_LIST)

    def _find_missing_authors(self) -> list[ns.PublicKey]:
        return [
            key
            for author, key in self._seen_authors.items()
            if author not in self._profiled_authors or (author not in self._listed_authors and author not in self._bot_authors)
        ]

    @override
    def read_sample_key(self, event: ns.Event) -> str:
        return event.author().to_hex()


def build_event_sample_strategy(crawl: CrawlConfig) -> EventSampleStrategy:
    return EventSampleStrategy(SAMPLE_KINDS, SAMPLE_WINDOW_S, EVENTS_PER_RELAY, crawl.page_timeout_s)


def build_user_sample_strategy(crawl: CrawlConfig, followup_urls: tuple[RelayUrl, ...]) -> UserSampleStrategy:
    return UserSampleStrategy(SAMPLE_WINDOW_S, NOTES_PER_RELAY, crawl.page_timeout_s, followup_urls)


def _build_recent_filter(kinds: tuple[int, ...], window_s: int, page_size: int) -> ns.Filter:
    since = ns.Timestamp.from_secs(int(time.time()) - window_s)
    return ns.Filter().kinds([ns.Kind(kind) for kind in kinds]).since(since).limit(page_size)


def _select_newest_profiles(profiles: list[ns.Event]) -> list[ns.Event]:
    newest: dict[PubkeyHex, ns.Event] = {}
    for profile in profiles:
        author = read_pubkey_hex(profile.author())
        current = newest.get(author)
        if _read_profile_object(profile) and (current is None or profile.created_at().as_secs() > current.created_at().as_secs()):
            newest[author] = profile
    return list(newest.values())


def _select_newest_relay_lists(events: list[ns.Event]) -> list[ns.Event]:
    newest: dict[tuple[PubkeyHex, int], ns.Event] = {}
    for event in events:
        key = (read_pubkey_hex(event.author()), event.kind().as_u16())
        current = newest.get(key)
        if current is None or event.created_at().as_secs() > current.created_at().as_secs():
            newest[key] = event
    return list(newest.values())


def _read_profile_object(profile: ns.Event) -> dict[str, object]:
    try:
        content: object = json.loads(profile.content())
    except json.JSONDecodeError:
        return {}
    return cast(dict[str, object], content) if isinstance(content, dict) else {}
