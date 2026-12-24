from collections.abc import AsyncIterator, Callable, Mapping
from dataclasses import dataclass
from enum import Enum, IntEnum, auto
from typing import NewType

from forenzo.core.shared.keys import EventIdHex, PubkeyHex

RelayUrl = NewType("RelayUrl", str)
type RelayDepths = Mapping[RelayUrl, int]


class ListKind(IntEnum):
    RELAY_LIST = 10002
    DM_RELAY_LIST = 10050


class FetchStatus(Enum):
    OK = auto()
    PARTIAL = auto()
    GAVE_UP = auto()
    REFUSED = auto()
    STOPPED = auto()


class StopReason(Enum):
    EXHAUSTED = auto()
    GOAL_REACHED = auto()
    REQUESTED = auto()


class RejectReason(Enum):
    AUTH_REQUIRED = "auth-required"
    RESTRICTED = "restricted"
    BLOCKED = "blocked"
    RATE_LIMITED = "rate-limited"
    POW = "pow"
    INVALID = "invalid"
    DUPLICATE = "duplicate"
    MUTE = "mute"
    ERROR = "error"


class RelayVerdict(Enum):
    PENDING = auto()
    AVAILABLE = auto()
    UNUSABLE = auto()


class RelayTrait(Enum):
    AUTH_REQUIRED = auto()
    AUTH_CHALLENGED = auto()
    PAYMENT_REQUIRED = auto()
    WRITES_RESTRICTED = auto()
    POW_REQUIRED = auto()
    NO_RELAY_INFO = auto()
    PARTIAL = auto()
    GAVE_UP = auto()
    REFUSED = auto()
    STOPPED = auto()
    INDEXER = auto()


@dataclass(frozen=True, slots=True)
class NodeStarted:
    url: RelayUrl


@dataclass(frozen=True, slots=True)
class NodeDiscovered:
    url: RelayUrl
    depth: int
    hops: int
    parent: RelayUrl | None
    via: ListKind | None


@dataclass(frozen=True, slots=True)
class NodeFetched:
    url: RelayUrl
    status: FetchStatus
    event_count: int
    attempts: int
    reason: str | None
    auth_challenged: bool
    explored: bool


@dataclass(frozen=True, slots=True)
class RelayInfo:
    name: str | None
    software: str | None
    supported_nips: tuple[int, ...]
    auth_required: bool
    payment_required: bool
    restricted_writes: bool
    min_pow_difficulty: int
    raw_json: str


@dataclass(frozen=True, slots=True)
class NodeInfoFetched:
    url: RelayUrl
    info: RelayInfo | None


@dataclass(frozen=True, slots=True)
class CrawlFinished:
    node_count: int
    dropped_by_cap: int
    aborted_count: int
    stop_reason: StopReason


type CrawlEvent = NodeStarted | NodeDiscovered | NodeFetched | NodeInfoFetched | CrawlFinished
type CrawlStopPredicate = Callable[[CrawlEvent], bool]


@dataclass(frozen=True, slots=True)
class RelayCheck:
    checked_at: int
    status: FetchStatus
    event_count: int
    attempts: int
    reason: str | None
    auth_challenged: bool


@dataclass(frozen=True, slots=True)
class RelayRecord:
    url: RelayUrl
    first_seen_at: int
    depth: int
    parent: RelayUrl | None
    via: ListKind | None
    check: RelayCheck | None
    info: RelayInfo | None
    explored_at: int | None = None


@dataclass(frozen=True, slots=True)
class UsabilityRules:
    can_authenticate: bool
    accepts_paid_relays: bool
    max_pow_difficulty: int


@dataclass(frozen=True, slots=True)
class RelayVerdictChange:
    record: RelayRecord
    previous: RelayVerdict | None
    current: RelayVerdict


@dataclass(frozen=True, slots=True)
class CrawlConfig:
    node_cap: int
    list_page_size: int
    saturation_pages: int
    max_pages_per_relay: int
    connect_timeout_s: float
    page_timeout_s: float
    nip11_timeout_s: float
    min_interval_s: float
    base_backoff_s: float
    max_backoff_s: float
    max_retries: int
    max_timeout_retries: int
    max_host_timeouts: int
    workers: int


@dataclass(frozen=True, slots=True)
class RelayList:
    event_id: EventIdHex
    author: PubkeyHex
    kind: ListKind
    urls: tuple[RelayUrl, ...]


@dataclass(frozen=True, slots=True)
class ListPage:
    event_ids: frozenset[EventIdHex]
    lists: tuple[RelayList, ...]
    oldest: int | None
    error: str | None


@dataclass(frozen=True, slots=True)
class ListFetch:
    status: FetchStatus
    event_count: int
    attempts: int
    reason: str | None


type CrawlFn = Callable[[CrawlConfig], AsyncIterator[CrawlEvent]]


@dataclass(frozen=True, slots=True)
class RelaySummary:
    name: str | None
    check_rows: tuple[tuple[str, str], ...]
    info_rows: tuple[tuple[str, str], ...]
    nip_rows: tuple[tuple[str, str], ...]
    origin_rows: tuple[tuple[str, str], ...]
