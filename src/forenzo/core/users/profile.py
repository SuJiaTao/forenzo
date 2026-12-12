import json
import unicodedata
from typing import cast

from forenzo.core.content.format import format_short_npub
from forenzo.core.media.url import is_fetchable_media_url
from forenzo.core.users.constants import (
    ABOUT_FIELD,
    BANNER_FIELD,
    BIDI_CONTROLS,
    BIRTHDAY_PARTS,
    DISPLAY_NAME_FIELDS,
    DISPLAY_NAME_MAX_LENGTH,
    KEPT_CONTROLS,
    PICTURE_FIELD,
    PROFILE_FIELD_LABELS,
    PROFILE_SECTION_SEPARATOR,
    PROXY_TAG_NAME,
    STRIPPED_CATEGORIES,
)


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


def format_profile_summary(raw_json: str) -> str:
    profile = _read_profile_content(_read_event_object(raw_json).get("content"))
    parts: list[str] = []
    about = profile.get(ABOUT_FIELD)
    if isinstance(about, str) and (cleaned := clean_about_text(about)):
        parts.append(cleaned)
    fields = [f"{label}: {value}" for key, label in PROFILE_FIELD_LABELS if (value := _format_profile_field(profile.get(key)))]
    if fields:
        parts.append("\n".join(fields))
    return PROFILE_SECTION_SEPARATOR.join(parts)


def clean_about_text(text: str) -> str:
    return "".join(char for char in text if char in KEPT_CONTROLS or (unicodedata.category(char) != "Cc" and char not in BIDI_CONTROLS)).strip()


def is_bridged_profile(tags: tuple[tuple[str, ...], ...]) -> bool:
    return any(tag[0] == PROXY_TAG_NAME for tag in tags if tag)


def read_profile_media_urls(raw_json: str) -> tuple[str | None, str | None]:
    profile = _read_profile_content(_read_event_object(raw_json).get("content"))
    return _read_fetchable_url(profile.get(PICTURE_FIELD)), _read_fetchable_url(profile.get(BANNER_FIELD))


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


def _format_profile_field(value: object) -> str:
    if isinstance(value, str):
        return clean_about_text(value)
    if isinstance(value, dict):
        birthday = cast(dict[str, object], value)
        return "-".join(str(part) for key in BIRTHDAY_PARTS if isinstance(part := birthday.get(key), int))
    return ""


def _read_fetchable_url(value: object) -> str | None:
    return value if isinstance(value, str) and is_fetchable_media_url(value) else None
