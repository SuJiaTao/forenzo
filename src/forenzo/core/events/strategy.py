from typing import override

import nostr_sdk as ns

from forenzo.core.events.constants import EVENTS_PER_RELAY, SAMPLE_KINDS
from forenzo.core.fetch.constants import SAMPLE_WINDOW_S
from forenzo.core.fetch.model import SampleStrategy, SlotWaiter
from forenzo.core.fetch.sample import build_recent_filter
from forenzo.core.network.relay_reader import RelayReader
from forenzo.core.relays.model import CrawlConfig, RelayUrl


class EventSampleStrategy(SampleStrategy):
    def __init__(self, kinds: tuple[int, ...], window_s: int, page_size: int, page_timeout_s: float) -> None:
        self._query = build_recent_filter(kinds, window_s, page_size)
        self._page_timeout_s = page_timeout_s

    @override
    async def fetch_relay_samples(self, url: RelayUrl, reader: RelayReader, wait_for_slot: SlotWaiter) -> tuple[list[ns.Event], str | None]:
        await wait_for_slot()
        return await reader.fetch_event_page(self._query, self._page_timeout_s)

    @override
    def read_sample_key(self, event: ns.Event) -> str:
        return event.id().to_hex()


def build_event_sample_strategy(crawl: CrawlConfig) -> EventSampleStrategy:
    return EventSampleStrategy(SAMPLE_KINDS, SAMPLE_WINDOW_S, EVENTS_PER_RELAY, crawl.page_timeout_s)
