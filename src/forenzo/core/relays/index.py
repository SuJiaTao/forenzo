import logging
from collections.abc import Iterable, Mapping
from pathlib import Path
from types import MappingProxyType

from forenzo.core.relays.crawler.url import normalize_relay_url
from forenzo.core.relays.model import RelayRecord, RelayUrl, RelayVerdict, RelayVerdictChange, UsabilityRules
from forenzo.core.relays.persistence.database import open_relay_database
from forenzo.core.relays.persistence.lease import acquire_relay_database_write_lease
from forenzo.core.relays.usability import classify_relay_usability

_log = logging.getLogger(__name__)


class RelayIndex:
    def __init__(self, rules: UsabilityRules) -> None:
        self._rules = rules
        self._index: dict[RelayVerdict, dict[RelayUrl, RelayRecord]] = {verdict: {} for verdict in RelayVerdict}

    def update_relay_record(self, record: RelayRecord) -> RelayVerdictChange:
        previous = self.find_relay_verdict(record.url)
        if previous is not None:
            del self._index[previous][record.url]
        current = classify_relay_usability(record, self._rules)
        self._index[current][record.url] = record
        return RelayVerdictChange(record, previous, current)

    def select_relay_records_by_verdict(self, verdict: RelayVerdict) -> Mapping[RelayUrl, RelayRecord]:
        return MappingProxyType(self._index[verdict])

    def find_relay_record(self, url: RelayUrl) -> RelayRecord | None:
        verdict = self.find_relay_verdict(url)
        return None if verdict is None else self._index[verdict][url]

    def reclassify_relay_records(self, rules: UsabilityRules) -> list[RelayVerdictChange]:
        self._rules = rules
        records = [record for bucket in self._index.values() for record in bucket.values()]
        changes = [self.update_relay_record(record) for record in records]
        return [change for change in changes if change.previous is not change.current]

    def clear_relay_records(self) -> None:
        for bucket in self._index.values():
            bucket.clear()

    def remove_relay_records(self, urls: Iterable[RelayUrl]) -> None:
        for url in urls:
            if (verdict := self.find_relay_verdict(url)) is not None:
                del self._index[verdict][url]

    def find_relay_verdict(self, url: RelayUrl) -> RelayVerdict | None:
        return next((verdict for verdict, bucket in self._index.items() if url in bucket), None)


def load_relay_index(path: Path, rules: UsabilityRules) -> RelayIndex:
    relay_index = RelayIndex(rules)
    with acquire_relay_database_write_lease(path), open_relay_database(path) as database:
        records = database.load_relay_records()
        invalid = {url for url in records if normalize_relay_url(url) != url}
        if invalid:
            database.delete_relay_urls(invalid)
            _log.info("purged %d invalid relay urls", len(invalid))
        for url, record in records.items():
            if url not in invalid:
                relay_index.update_relay_record(record)
    return relay_index


def clear_relay_index(path: Path, relay_index: RelayIndex) -> None:
    with acquire_relay_database_write_lease(path), open_relay_database(path) as database:
        database.delete_relay_records()
    relay_index.clear_relay_records()


def clear_pending_relay_index(path: Path, relay_index: RelayIndex) -> None:
    urls = list(relay_index.select_relay_records_by_verdict(RelayVerdict.PENDING))
    with acquire_relay_database_write_lease(path), open_relay_database(path) as database:
        database.delete_relay_urls(urls)
    relay_index.remove_relay_records(urls)
    _log.info("cleared %d pending relays", len(urls))
