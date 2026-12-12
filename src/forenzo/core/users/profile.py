import json
import unicodedata
from typing import cast

from forenzo.core.content.format import format_short_npub
from forenzo.core.users.constants import DISPLAY_NAME_FIELDS, DISPLAY_NAME_MAX_LENGTH, STRIPPED_CATEGORIES


def read_profile_created_at(raw_json: str) -> int:
    created_at = _read_event_object(raw_json).get("created_at")
    return created_at if isinstance(created_at, int) else 0


def read_display_name(raw_json: str) -> str:
    event = _read_event_object(raw_json)
    profile = _read_profile_content(event.get("content"))
    for field in DISPLAY_NAME_FIELDS:
        value = profile.get(field)
        if isinstance(value, str) and (name := clean_profile_text(value)):
            return name
    pubkey = event.get("pubkey")
    return format_short_npub(bytes.fromhex(pubkey if isinstance(pubkey, str) else ""))


def clean_profile_text(text: str) -> str:
    return "".join(char for char in text if unicodedata.category(char) not in STRIPPED_CATEGORIES).strip()[:DISPLAY_NAME_MAX_LENGTH]


def _read_event_object(raw_json: str) -> dict[str, object]:
    return cast(dict[str, object], json.loads(raw_json))


def _read_profile_content(value: object) -> dict[str, object]:
    if not isinstance(value, str):
        return {}
    try:
        content: object = json.loads(value)
    except json.JSONDecodeError:
        return {}
    return cast(dict[str, object], content) if isinstance(content, dict) else {}
