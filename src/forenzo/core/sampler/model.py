from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Protocol

import nostr_sdk as ns

from forenzo.core.directory.crawler.fetch import RelayReader
from forenzo.core.directory.model import CrawlConfig, RelayUrl


@dataclass(frozen=True, slots=True)
class Sighting:
    key: str
    relay_url: RelayUrl
    raw_json: str


@dataclass(frozen=True, slots=True)
class SamplerConfig:
    target: int
    max_relays: int
    workers: int
    crawl: CrawlConfig


type SightingCallback = Callable[[Sighting], None]
type SlotWaiter = Callable[[], Awaitable[None]]
type SampleFetcher = Callable[[RelayUrl, RelayReader, SlotWaiter], Awaitable[tuple[list[ns.Event], str | None]]]


class SampleStrategy(Protocol):
    @property
    def followup_urls(self) -> tuple[RelayUrl, ...]: ...

    async def fetch_relay_samples(self, url: RelayUrl, reader: RelayReader, wait_for_slot: SlotWaiter) -> tuple[list[ns.Event], str | None]: ...

    async def fetch_followup_samples(self, url: RelayUrl, reader: RelayReader, wait_for_slot: SlotWaiter) -> tuple[list[ns.Event], str | None]: ...

    def read_sample_key(self, event: ns.Event) -> str: ...
