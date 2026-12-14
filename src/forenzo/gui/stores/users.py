from collections.abc import Iterable

from PySide6.QtCore import QObject, Signal

from forenzo.core.sampler.model import Sighting
from forenzo.core.shared.keys import PubkeyHex
from forenzo.core.users.index import UserIndex
from forenzo.core.users.model import UserRecord
from forenzo.gui.stores.model import StoreChange


class UserStore(QObject):
    changed = Signal(object)

    def __init__(self, index: UserIndex) -> None:
        super().__init__()
        self._index = index

    def snapshot_user_keys(self) -> frozenset[PubkeyHex]:
        return self._index.snapshot_user_keys()

    def find_user_record(self, pubkey: PubkeyHex) -> UserRecord | None:
        return self._index.find_user_record(pubkey)

    def list_users_by_last_seen(self) -> list[UserRecord]:
        return self._index.list_users_by_last_seen()

    def apply_user_sightings(self, sightings: Iterable[Sighting], now: float) -> None:
        records = (self._index.record_user_sighting(sighting, now) for sighting in sightings)
        upserted = frozenset(record.pubkey for record in records if record is not None)
        if upserted:
            self.changed.emit(StoreChange(upserted=upserted))

    def clear_user_records(self) -> None:
        self._index.clear_user_index()
        self.changed.emit(StoreChange[PubkeyHex](cleared=True))
