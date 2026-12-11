from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass

from tools.crawler.shared.model import CrawlEvent, ListKind, RelayUrl


@dataclass(frozen=True, slots=True)
class CrawlConfig:
    seeds: tuple[RelayUrl, ...]
    node_cap: int
    list_truncate: int
    fetch_timeout_s: float
    min_interval_s: float
    base_backoff_s: float
    max_retries: int
    workers: int


@dataclass(frozen=True, slots=True)
class RelayList:
    author: str
    kind: ListKind
    urls: tuple[RelayUrl, ...]
    original_count: int


type CrawlFn = Callable[[CrawlConfig], AsyncIterator[CrawlEvent]]
