from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Protocol

import nostr_sdk as ns

from forenzo.core.network.relay_reader import RelayReader
from forenzo.core.relays.model import CrawlConfig, RelayUrl
from forenzo.core.shared.keys import EventIdHex, PubkeyHex


@dataclass(frozen=True, slots=True)
class Sighting:
    key: PubkeyHex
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
    async def fetch_relay_samples(self, url: RelayUrl, reader: RelayReader, wait_for_slot: SlotWaiter) -> tuple[list[ns.Event], str | None]: ...

    def read_sample_key(self, event: ns.Event) -> PubkeyHex: ...


@dataclass(frozen=True, slots=True)
class AuthorRequest:
    relay_url: RelayUrl
    authors: tuple[PubkeyHex, ...]


@dataclass(frozen=True, slots=True)
class AuthorEventQuery:
    kinds: tuple[int, ...]
    per_author_limit: int
    since: int | None


@dataclass(frozen=True, slots=True)
class FetchedEvent:
    event_id: EventIdHex
    author: PubkeyHex
    relay_url: RelayUrl
    raw_json: str
