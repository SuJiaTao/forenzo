import logging
from collections.abc import Iterable, Mapping
from pathlib import Path
from types import MappingProxyType

from forenzo.core.directory.crawler.url import normalize_relay_url
from forenzo.core.directory.model import RelayRecord, RelayUrl, RelayVerdict, RelayVerdictChange, UsabilityRules
from forenzo.core.directory.store.lease import acquire_relay_store_write_lease
from forenzo.core.directory.store.relay_store import open_relay_store
from forenzo.core.directory.usability import classify_relay_usability

_log = logging.getLogger(__name__)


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

    def find_relay_record(self, url: RelayUrl) -> RelayRecord | None:
        verdict = self._find_relay_verdict(url)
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
            if (verdict := self._find_relay_verdict(url)) is not None:
                del self._index[verdict][url]

    def _find_relay_verdict(self, url: RelayUrl) -> RelayVerdict | None:
        return next((verdict for verdict, bucket in self._index.items() if url in bucket), None)


def load_relay_directory(path: Path, rules: UsabilityRules) -> RelayDirectory:
    directory = RelayDirectory(rules)
    with acquire_relay_store_write_lease(path), open_relay_store(path) as store:
        records = store.load_relay_records()
        invalid = {url for url in records if normalize_relay_url(url) != url}
        if invalid:
            store.delete_relay_urls(invalid)
            _log.info("purged %d invalid relay urls", len(invalid))
        for url, record in records.items():
            if url not in invalid:
                directory.update_relay_record(record)
    return directory


def clear_relay_directory(path: Path, directory: RelayDirectory) -> None:
    with acquire_relay_store_write_lease(path), open_relay_store(path) as store:
        store.delete_relay_records()
    directory.clear_relay_records()


def clear_pending_relay_directory(path: Path, directory: RelayDirectory) -> None:
    urls = list(directory.select_relay_records_by_verdict(RelayVerdict.PENDING))
    with acquire_relay_store_write_lease(path), open_relay_store(path) as store:
        store.delete_relay_urls(urls)
    directory.remove_relay_records(urls)
    _log.info("cleared %d pending relays", len(urls))
