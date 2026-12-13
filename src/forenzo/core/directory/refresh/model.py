from collections.abc import Callable, Mapping
from dataclasses import dataclass
from enum import Enum, auto
from typing import Protocol

from forenzo.core.directory.crawler.constants import CONNECT_TIMEOUT_S, NIP11_TIMEOUT_S, PAGE_TIMEOUT_S
from forenzo.core.directory.model import CrawlConfig, CrawlEvent, RelayDepths, RelayRecord, RelayUrl
from forenzo.core.directory.refresh.constants import (
    BASE_RELAYS,
    CHECK_PAGES_PER_RELAY,
    CHECK_WORKERS,
    CORE_DEPTH,
    CORE_RECHECK_S,
    DEPTH_BIAS_PERCENT,
    DRAIN_BATCH_SIZE,
    EXPLORE_NEW_RELAY_GOAL,
    GROWTH_PER_HOUR,
    HEALTH_BATCH_SIZE,
    MAX_RELAYS,
    OTHER_RECHECK_S,
    SEED_NEW_RELAY_GOAL,
    SEED_SAMPLE_SIZE,
    UNUSABLE_RECHECK_S,
)


class RefreshPlan(Protocol):
    @property
    def max_hops(self) -> int | None: ...

    def select_refresh_seeds(self, records: Mapping[RelayUrl, RelayRecord], now: int) -> RelayDepths: ...


@dataclass(frozen=True, slots=True)
class RefreshSettings:
    seed_sample_size: int = SEED_SAMPLE_SIZE
    seed_new_relay_goal: int = SEED_NEW_RELAY_GOAL
    check_workers: int = CHECK_WORKERS
    check_pages_per_relay: int = CHECK_PAGES_PER_RELAY
    connect_timeout_s: float = CONNECT_TIMEOUT_S
    page_timeout_s: float = PAGE_TIMEOUT_S
    nip11_timeout_s: float = NIP11_TIMEOUT_S
    base_relays: int = BASE_RELAYS
    max_relays: int = MAX_RELAYS
    growth_per_hour: int = GROWTH_PER_HOUR
    depth_bias_percent: int = DEPTH_BIAS_PERCENT
    core_depth: int = CORE_DEPTH
    core_recheck_s: int = CORE_RECHECK_S
    other_recheck_s: int = OTHER_RECHECK_S
    unusable_recheck_s: int = UNUSABLE_RECHECK_S
    health_batch_size: int = HEALTH_BATCH_SIZE
    drain_batch_size: int = DRAIN_BATCH_SIZE
    explore_new_relay_goal: int = EXPLORE_NEW_RELAY_GOAL


@dataclass(frozen=True, slots=True)
class RefreshConfig:
    plan: RefreshPlan
    crawl: CrawlConfig
    new_relay_goal: int | None


@dataclass(frozen=True, slots=True)
class RefreshUpdate:
    event: CrawlEvent
    record: RelayRecord | None


type RefreshUpdateCallback = Callable[[RefreshUpdate], None]


class GrowthState(Enum):
    FILL = auto()
    GROW = auto()
    HOLD = auto()


class ServiceActivity(Enum):
    HEALTH = auto()
    DRAIN = auto()
    SEED = auto()
    EXPLORE = auto()
    IDLE = auto()


@dataclass(frozen=True, slots=True)
class ServiceStatus:
    state: GrowthState
    activity: ServiceActivity
    available: int
    pending: int
    known: int


type ServiceStatusCallback = Callable[[ServiceStatus], None]
