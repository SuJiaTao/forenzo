from pathlib import Path

from forenzo.core.fetch.constants import PROFILE_KIND
from forenzo.core.fetch.model import Sighting
from forenzo.core.shared.keys import PubkeyHex
from forenzo.core.users.model import UserRecord
from forenzo.core.users.persistence.database import open_user_database
from forenzo.core.users.profile import read_event_kind, read_profile_created_at


class UserIndex:
    def __init__(self) -> None:
        self._records: dict[PubkeyHex, UserRecord] = {}

    def snapshot_user_keys(self) -> frozenset[PubkeyHex]:
        return frozenset(self._records)

    def find_user_record(self, pubkey: PubkeyHex) -> UserRecord | None:
        return self._records.get(pubkey)

    def update_user_record(self, record: UserRecord) -> None:
        self._records[record.pubkey] = record

    def record_user_sighting(self, sighting: Sighting, now: float) -> UserRecord | None:
        if read_event_kind(sighting.raw_json) != PROFILE_KIND:
            return self._record_relay_list(sighting)
        created_at = read_profile_created_at(sighting.raw_json)
        pubkey = PubkeyHex(sighting.key)
        record = self._records.get(pubkey)
        if record is None:
            record = UserRecord(pubkey, sighting.raw_json, created_at, [], now, now, 0)
            self._records[pubkey] = record
        elif created_at > record.profile_created_at:
            record.profile_json = sighting.raw_json
            record.profile_created_at = created_at
        if sighting.relay_url not in record.relay_urls:
            record.relay_urls.append(sighting.relay_url)
        record.last_seen = now
        record.sighting_count += 1
        return record

    def list_users_by_last_seen(self) -> list[UserRecord]:
        return sorted(self._records.values(), key=lambda record: record.last_seen, reverse=True)

    def clear_user_index(self) -> None:
        self._records.clear()

    def _record_relay_list(self, sighting: Sighting) -> UserRecord | None:
        record = self._records.get(PubkeyHex(sighting.key))
        if record is None:
            return None
        kind = read_event_kind(sighting.raw_json)
        current = record.relay_list_jsons.get(kind)
        if current is None or read_profile_created_at(sighting.raw_json) > read_profile_created_at(current):
            record.relay_list_jsons[kind] = sighting.raw_json
        return record


def load_user_index(path: Path) -> UserIndex:
    user_index = UserIndex()
    with open_user_database(path) as database:
        for record in database.load_user_records():
            user_index.update_user_record(record)
    return user_index
