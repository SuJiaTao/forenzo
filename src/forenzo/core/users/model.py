from dataclasses import dataclass, field

from forenzo.core.relays.model import RelayUrl
from forenzo.core.shared.keys import PubkeyHex


@dataclass(slots=True)
class UserRecord:
    pubkey: PubkeyHex
    profile_json: str
    profile_created_at: int
    relay_urls: list[RelayUrl]
    first_seen: float
    last_seen: float
    sighting_count: int
    relay_list_jsons: dict[int, str] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class ProfileSummary:
    about: str
    fields: tuple[tuple[str, str], ...]


@dataclass(frozen=True, slots=True)
class UnresolvedAuthor:
    pubkey: PubkeyHex
    relay_url: RelayUrl
    note_jsons: tuple[str, ...]
