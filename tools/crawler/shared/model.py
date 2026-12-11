from dataclasses import dataclass
from enum import Enum, IntEnum, auto
from typing import NewType

RelayUrl = NewType("RelayUrl", str)


class ListKind(IntEnum):
    RELAY_LIST = 10002
    DM_RELAY_LIST = 10050


class FetchStatus(Enum):
    OK = auto()
    PARTIAL = auto()
    GAVE_UP = auto()
    REFUSED = auto()


@dataclass(frozen=True, slots=True)
class NodeDiscovered:
    url: RelayUrl
    depth: int
    parent: RelayUrl | None
    via: ListKind | None


@dataclass(frozen=True, slots=True)
class NodeFetched:
    url: RelayUrl
    status: FetchStatus
    event_count: int
    attempts: int
    reason: str | None


@dataclass(frozen=True, slots=True)
class RelayInfo:
    name: str | None
    software: str | None
    supported_nips: tuple[int, ...]
    auth_required: bool
    payment_required: bool


@dataclass(frozen=True, slots=True)
class NodeInfoFetched:
    url: RelayUrl
    info: RelayInfo | None


@dataclass(frozen=True, slots=True)
class CrawlFinished:
    node_count: int
    dropped_by_cap: int


type CrawlEvent = NodeDiscovered | NodeFetched | NodeInfoFetched | CrawlFinished
