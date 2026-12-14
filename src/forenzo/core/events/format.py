import json

import nostr_sdk as ns

from forenzo.core.events.constants import AGE_UNITS, ELLIPSIS, JSON_INDENT, NPUB_HEAD_LENGTH, NPUB_TAIL_LENGTH
from forenzo.core.shared.keys import PubkeyHex


def format_npub(author: PubkeyHex) -> str:
    return ns.PublicKey.parse(author).to_bech32()


def format_short_npub(author: PubkeyHex) -> str:
    npub = format_npub(author)
    return f"{npub[:NPUB_HEAD_LENGTH]}{ELLIPSIS}{npub[-NPUB_TAIL_LENGTH:]}"


def format_event_age(created_at: int, now: int) -> str:
    age = max(0, now - created_at)
    for unit_seconds, suffix in AGE_UNITS:
        if age >= unit_seconds:
            return f"{age // unit_seconds}{suffix}"
    return f"{age}s"


def format_event_json(raw_json: str) -> str:
    return json.dumps(json.loads(raw_json), indent=JSON_INDENT, ensure_ascii=False)
