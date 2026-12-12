from collections.abc import Mapping
from pathlib import Path
from types import MappingProxyType

from forenzo.core.directory.model import RelayRecord, RelayUrl, RelayVerdict, RelayVerdictChange, UsabilityRules
from forenzo.core.directory.store.lease import acquire_relay_store_write_lease
from forenzo.core.directory.store.relay_store import open_relay_store
from forenzo.core.directory.usability import classify_relay_usability


class RelayDirectory:
    def __init__(self, rules: UsabilityRules) -> None:
        self._rules = rules
        self._index: dict[RelayVerdict, dict[RelayUrl, RelayRecord]] = {verdict: {} for verdict in RelayVerdict}

    def update_relay_record(self, record: RelayRecord) -> RelayVerdictChange:
        previous = self._find_relay_verdict(record.url)
        if previous is not None:
            del self._index[previous][record.url]
        current = classify_relay_usability(record, self._rules)
        self._index[current][record.url] = record
        return RelayVerdictChange(record, previous, current)

    def select_relay_records_by_verdict(self, verdict: RelayVerdict) -> Mapping[RelayUrl, RelayRecord]:
        return MappingProxyType(self._index[verdict])

    def reclassify_relay_records(self, rules: UsabilityRules) -> list[RelayVerdictChange]:
        self._rules = rules
        records = [record for bucket in self._index.values() for record in bucket.values()]
        changes = [self.update_relay_record(record) for record in records]
        return [change for change in changes if change.previous is not change.current]

    def clear_relay_records(self) -> None:
        for bucket in self._index.values():
            bucket.clear()

    def _find_relay_verdict(self, url: RelayUrl) -> RelayVerdict | None:
        return next((verdict for verdict, bucket in self._index.items() if url in bucket), None)


def load_relay_directory(path: Path, rules: UsabilityRules) -> RelayDirectory:
    directory = RelayDirectory(rules)
    with open_relay_store(path) as store:
        for record in store.load_relay_records().values():
            directory.update_relay_record(record)
    return directory


def clear_relay_directory(path: Path, directory: RelayDirectory) -> None:
    with acquire_relay_store_write_lease(path), open_relay_store(path) as store:
        store.delete_relay_records()
    directory.clear_relay_records()
