import json
from typing import cast

from forenzo.core.events.format import format_short_npub
from forenzo.core.media.url import is_fetchable_media_url
from forenzo.core.shared.keys import PubkeyHex
from forenzo.core.shared.text import sanitize_display_text, sanitize_inline_text
from forenzo.core.users.constants import (
    ABOUT_FIELD,
    BANNER_FIELD,
    BIRTHDAY_DAY_KEY,
    BIRTHDAY_DAY_RANGE,
    BIRTHDAY_MONTH_KEY,
    BIRTHDAY_MONTH_RANGE,
    BIRTHDAY_YEAR_KEY,
    BIRTHDAY_YEAR_RANGE,
    BOT_FIELD,
    DISPLAY_NAME_FIELDS,
    DISPLAY_NAME_MAX_LENGTH,
    MONTH_NAMES,
    PICTURE_FIELD,
    PROFILE_FIELD_LABELS,
    PROXY_TAG_NAME,
)
from forenzo.core.users.model import ProfileSummary


def read_profile_created_at(raw_json: str) -> int:
    created_at = _read_event_object(raw_json).get("created_at")
    return created_at if isinstance(created_at, int) else 0


def read_event_kind(raw_json: str) -> int:
    kind = _read_event_object(raw_json).get("kind")
    return kind if isinstance(kind, int) else -1


def read_display_name(raw_json: str) -> str:
    event = _read_event_object(raw_json)
    profile = _read_profile_content(event.get("content"))
    for field in DISPLAY_NAME_FIELDS:
        value = profile.get(field)
        if isinstance(value, str) and (name := sanitize_inline_text(value)[:DISPLAY_NAME_MAX_LENGTH]):
            return name
    pubkey = event.get("pubkey")
    return format_short_npub(PubkeyHex(pubkey if isinstance(pubkey, str) else ""))


def read_profile_summary(raw_json: str) -> ProfileSummary:
    profile = _read_profile_content(_read_event_object(raw_json).get("content"))
    about = profile.get(ABOUT_FIELD)
    fields = tuple((label, value) for key, label in PROFILE_FIELD_LABELS if (value := _format_profile_field(profile.get(key))))
    return ProfileSummary(sanitize_display_text(about) if isinstance(about, str) else "", fields)


def format_profile_birthday(birthday: dict[str, object]) -> str:
    day = _read_birthday_part(birthday.get(BIRTHDAY_DAY_KEY), BIRTHDAY_DAY_RANGE)
    month = _read_birthday_part(birthday.get(BIRTHDAY_MONTH_KEY), BIRTHDAY_MONTH_RANGE)
    year = _read_birthday_part(birthday.get(BIRTHDAY_YEAR_KEY), BIRTHDAY_YEAR_RANGE)
    parts: list[str] = []
    if month is not None:
        if day is not None:
            parts.append(str(day))
        parts.append(MONTH_NAMES[month - 1])
    if year is not None:
        parts.append(str(year))
    return " ".join(parts)


def is_bridged_profile(tags: tuple[tuple[str, ...], ...]) -> bool:
    return any(tag[0] == PROXY_TAG_NAME for tag in tags if tag)


def is_bot_profile(raw_json: str) -> bool:
    return _read_profile_content(_read_event_object(raw_json).get("content")).get(BOT_FIELD) is True


def read_profile_media_urls(raw_json: str) -> tuple[str | None, str | None]:
    profile = _read_profile_content(_read_event_object(raw_json).get("content"))
    return _read_fetchable_url(profile.get(PICTURE_FIELD)), _read_fetchable_url(profile.get(BANNER_FIELD))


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
        return sanitize_inline_text(value)
    if isinstance(value, dict):
        return format_profile_birthday(cast(dict[str, object], value))
    return ""


def _read_fetchable_url(value: object) -> str | None:
    return value if isinstance(value, str) and is_fetchable_media_url(value) else None


def _read_birthday_part(value: object, valid: range) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) and value in valid else None
