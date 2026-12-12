from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from forenzo.core.directory.model import CrawlConfig, CrawlEvent, RelayRecord, RelayUrl


class RefreshPlan(Protocol):
    @property
    def max_depth(self) -> int | None: ...

    def select_refresh_seeds(self, records: Mapping[RelayUrl, RelayRecord], now: int) -> tuple[RelayUrl, ...]: ...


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
