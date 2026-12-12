from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass

from tools.crawler.shared.model import CrawlEvent, FetchStatus, ListKind, RelayUrl


@dataclass(frozen=True, slots=True)
class CrawlConfig:
    seeds: tuple[RelayUrl, ...]
    node_cap: int
    list_truncate: int
    child_cap: int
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


@dataclass(frozen=True, slots=True)
class ListFetch:
    status: FetchStatus
    lists: tuple[RelayList, ...]
    event_count: int
    reason: str | None


type CrawlFn = Callable[[CrawlConfig], AsyncIterator[CrawlEvent]]
