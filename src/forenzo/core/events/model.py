from dataclasses import dataclass
from enum import Enum

from forenzo.core.relays.model import RelayUrl


class PostType(Enum):
    TEXT = "text"
    REPLY = "reply"
    QUOTE = "quote"
    MEDIA = "media"


@dataclass(frozen=True, slots=True)
class EventView:
    event_id: str
    author: bytes
    created_at: int
    content: str
    tags: tuple[tuple[str, ...], ...]
    client: str | None
    post_type: PostType
    raw_json: str


@dataclass(frozen=True, slots=True)
class OutboxRequest:
    relay_url: RelayUrl
    authors: tuple[str, ...]
