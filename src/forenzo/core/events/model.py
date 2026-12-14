from dataclasses import dataclass
from enum import Enum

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
