import json
from typing import cast

from forenzo.core.events.constants import CLIENT_NAME_MAX_LENGTH, MEDIA_URL_PATTERN, QUOTE_URI_PREFIXES
from forenzo.core.events.model import EventView, PostType
from forenzo.core.shared.keys import EventIdHex, PubkeyHex


def parse_event_view(raw_json: str) -> EventView:
    event = cast(dict[str, object], json.loads(raw_json))
    tags = _read_event_tags(event.get("tags"))
    content = _read_string(event.get("content"))
    client = _find_tag_value(tags, "client")
    return EventView(
        event_id=EventIdHex(_read_string(event.get("id"))),
        author=PubkeyHex(_read_string(event.get("pubkey"))),
        created_at=_read_integer(event.get("created_at")),
        content=content,
        tags=tags,
        client=None if client is None else client[:CLIENT_NAME_MAX_LENGTH],
        post_type=_classify_post_type(tags, content),
        raw_json=raw_json,
    )


def _read_string(value: object) -> str:
    return value if isinstance(value, str) else ""


def _read_integer(value: object) -> int:
    return value if isinstance(value, int) else 0


def _read_event_tags(value: object) -> tuple[tuple[str, ...], ...]:
    if not isinstance(value, list):
        return ()
    return tuple(
        tuple(item for item in cast(list[object], tag) if isinstance(item, str)) for tag in cast(list[object], value) if isinstance(tag, list)
    )


def _find_tag_value(tags: tuple[tuple[str, ...], ...], name: str) -> str | None:
    return next((tag[1] for tag in tags if len(tag) > 1 and tag[0] == name), None)


def _classify_post_type(tags: tuple[tuple[str, ...], ...], content: str) -> PostType:
    names = [tag[0] for tag in tags if tag]
    if any(tag[0] == "e" and (len(tag) < 4 or tag[3] != "mention") for tag in tags if tag):
        return PostType.REPLY
    if "q" in names or any(prefix in content for prefix in QUOTE_URI_PREFIXES):
        return PostType.QUOTE
    if "imeta" in names or MEDIA_URL_PATTERN.search(content):
        return PostType.MEDIA
    return PostType.TEXT
