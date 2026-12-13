import json
import logging
import time
from typing import cast, override

import nostr_sdk as ns

from forenzo.core.directory.crawler.fetch import RelayReader
from forenzo.core.directory.model import CrawlConfig, ListKind, RelayUrl
from forenzo.core.sampler.constants import EVENTS_PER_RELAY, NOTE_KIND, NOTES_PER_RELAY, PROFILE_KIND, SAMPLE_KINDS, SAMPLE_WINDOW_S
from forenzo.core.sampler.model import SampleStrategy, SlotWaiter

_log = logging.getLogger(__name__)


class EventSampleStrategy(SampleStrategy):
    def __init__(self, kinds: tuple[int, ...], window_s: int, page_size: int, page_timeout_s: float) -> None:
        self._query = _build_recent_filter(kinds, window_s, page_size)
        self._page_timeout_s = page_timeout_s

    @override
    async def fetch_relay_samples(self, url: RelayUrl, reader: RelayReader, wait_for_slot: SlotWaiter) -> tuple[list[ns.Event], str | None]:
        await wait_for_slot()
        return await reader.fetch_event_page(self._query, self._page_timeout_s)

    @override
    def read_sample_key(self, event: ns.Event) -> str:
        return event.id().to_hex()


class UserSampleStrategy(SampleStrategy):
    def __init__(self, window_s: int, page_size: int, page_timeout_s: float) -> None:
        self._note_query = _build_recent_filter((NOTE_KIND,), window_s, page_size)
        self._page_timeout_s = page_timeout_s

    @override
    async def fetch_relay_samples(self, url: RelayUrl, reader: RelayReader, wait_for_slot: SlotWaiter) -> tuple[list[ns.Event], str | None]:
        await wait_for_slot()
        notes, note_error = await reader.fetch_event_page(self._note_query, self._page_timeout_s)
        authors = {note.author().to_hex(): note.author() for note in notes}
        if not authors:
            return [], note_error
        await wait_for_slot()
        profile_query = ns.Filter().kinds([ns.Kind(PROFILE_KIND)]).authors(list(authors.values()))
        profiles, profile_error = await reader.fetch_event_page(profile_query, self._page_timeout_s)
        newest = _select_newest_profiles(profiles)
        resolved = [profile for profile in newest if _read_profile_object(profile).get("bot") is not True]
        unresolved = len(authors.keys() - {profile.author().to_hex() for profile in newest})
        relay_lists: list[ns.Event] = []
        if resolved:
            await wait_for_slot()
            list_query = ns.Filter().kinds([ns.Kind(kind) for kind in ListKind]).authors([profile.author() for profile in resolved])
            list_events, _ = await reader.fetch_event_page(list_query, self._page_timeout_s)
            relay_lists = _select_newest_relay_lists(list_events)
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
    def read_sample_key(self, event: ns.Event) -> str:
        return event.author().to_hex()


def build_event_sample_strategy(crawl: CrawlConfig) -> EventSampleStrategy:
    return EventSampleStrategy(SAMPLE_KINDS, SAMPLE_WINDOW_S, EVENTS_PER_RELAY, crawl.page_timeout_s)


def build_user_sample_strategy(crawl: CrawlConfig) -> UserSampleStrategy:
    return UserSampleStrategy(SAMPLE_WINDOW_S, NOTES_PER_RELAY, crawl.page_timeout_s)


def _build_recent_filter(kinds: tuple[int, ...], window_s: int, page_size: int) -> ns.Filter:
    since = ns.Timestamp.from_secs(int(time.time()) - window_s)
    return ns.Filter().kinds([ns.Kind(kind) for kind in kinds]).since(since).limit(page_size)


def _select_newest_profiles(profiles: list[ns.Event]) -> list[ns.Event]:
    newest: dict[str, ns.Event] = {}
    for profile in profiles:
        author = profile.author().to_hex()
        current = newest.get(author)
        if _read_profile_object(profile) and (current is None or profile.created_at().as_secs() > current.created_at().as_secs()):
            newest[author] = profile
    return list(newest.values())


def _select_newest_relay_lists(events: list[ns.Event]) -> list[ns.Event]:
    newest: dict[tuple[str, int], ns.Event] = {}
    for event in events:
        key = (event.author().to_hex(), event.kind().as_u16())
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
