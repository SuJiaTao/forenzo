from dataclasses import dataclass
from enum import Enum

from forenzo.core.relays.model import RelayUrl
from forenzo.core.shared.keys import EventIdHex, PubkeyHex


class PostType(Enum):
    TEXT = "text"
    REPLY = "reply"
    QUOTE = "quote"
    MEDIA = "media"


@dataclass(frozen=True, slots=True)
class EventView:
    event_id: EventIdHex
    author: PubkeyHex
    created_at: int
    content: str
    tags: tuple[tuple[str, ...], ...]
    client: str | None
    post_type: PostType
    raw_json: str


@dataclass(frozen=True, slots=True)
class OutboxRequest:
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
