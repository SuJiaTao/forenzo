from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from forenzo.core.directory.crawler.constants import CONNECT_TIMEOUT_S, NIP11_TIMEOUT_S, PAGE_TIMEOUT_S
from forenzo.core.directory.model import CrawlConfig, CrawlEvent, RelayDepths, RelayRecord, RelayUrl
from forenzo.core.directory.refresh.constants import CHECK_PAGES_PER_RELAY, CHECK_WORKERS, SEED_NEW_RELAY_GOAL, SEED_SAMPLE_SIZE, STALE_AFTER_S


class RefreshPlan(Protocol):
    @property
    def max_hops(self) -> int | None: ...

    def select_refresh_seeds(self, records: Mapping[RelayUrl, RelayRecord], now: int) -> RelayDepths: ...


@dataclass(frozen=True, slots=True)
class RefreshSettings:
    seed_sample_size: int = SEED_SAMPLE_SIZE
    seed_new_relay_goal: int = SEED_NEW_RELAY_GOAL
    check_workers: int = CHECK_WORKERS
    stale_after_s: int = STALE_AFTER_S
    check_pages_per_relay: int = CHECK_PAGES_PER_RELAY
    connect_timeout_s: float = CONNECT_TIMEOUT_S
    page_timeout_s: float = PAGE_TIMEOUT_S
    nip11_timeout_s: float = NIP11_TIMEOUT_S


@dataclass(frozen=True, slots=True)
class RefreshConfig:
    plan: RefreshPlan
    crawl: CrawlConfig
    new_relay_goal: int | None
    ok_relay_goal: int | None
    time_budget_s: float | None
    batch_size: int
    flush_interval_s: float
    database_path: Path


@dataclass(frozen=True, slots=True)
class RefreshUpdate:
    event: CrawlEvent
    record: RelayRecord | None


type RefreshUpdateCallback = Callable[[RefreshUpdate], None]
