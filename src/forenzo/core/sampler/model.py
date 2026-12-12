from collections.abc import Callable
from dataclasses import dataclass

from forenzo.core.directory.model import CrawlConfig, RelayUrl


@dataclass(frozen=True, slots=True)
class EventSighting:
    event_id: str
    relay_url: RelayUrl
    raw_json: str


@dataclass(frozen=True, slots=True)
class SamplerConfig:
    kinds: tuple[int, ...]
    window_s: int
    events_per_relay: int
    target: int
    max_relays: int
    workers: int
    crawl: CrawlConfig


type EventSightingCallback = Callable[[EventSighting], None]
