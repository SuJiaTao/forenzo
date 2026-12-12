from dataclasses import dataclass

from forenzo.core.directory.model import RelayUrl


@dataclass(slots=True)
class UserRecord:
    pubkey: str
    profile_json: str
    profile_created_at: int
    relay_urls: list[RelayUrl]
    first_seen: float
    last_seen: float
    sighting_count: int
