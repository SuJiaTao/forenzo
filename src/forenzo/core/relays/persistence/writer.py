import queue
import time
from collections.abc import Generator, Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path

from forenzo.core.relays.model import RelayRecord, RelayUrl
from forenzo.core.relays.persistence.database import open_relay_database


class RelayRecordWriter:
    def __init__(self, batch_size: int, flush_interval_s: float) -> None:
        self._batch_size = batch_size
        self._flush_interval_s = flush_interval_s
        self._queue: queue.Queue[RelayRecord | None] = queue.Queue()

    def submit_relay_record(self, record: RelayRecord) -> None:
        self._queue.put(record)

    def close_relay_record_queue(self) -> None:
        self._queue.put(None)

    def write_relay_records_until_closed(self, path: Path) -> None:
        with open_relay_database(path) as database:
            for batch in self._collect_relay_record_batches():
                database.save_relay_records(batch)

    def _collect_relay_record_batches(self) -> Iterator[list[RelayRecord]]:
        while True:
            batch: dict[RelayUrl, RelayRecord] = {}
            deadline = time.monotonic() + self._flush_interval_s
            while len(batch) < self._batch_size:
                try:
                    record = self._queue.get(timeout=max(deadline - time.monotonic(), 0))
                except queue.Empty:
                    break
                if record is None:
                    if batch:
                        yield list(batch.values())
                    return
                batch[record.url] = record
            if batch:
                yield list(batch.values())


@contextmanager
def open_relay_record_writer(path: Path, batch_size: int, flush_interval_s: float) -> Generator[RelayRecordWriter]:
    writer = RelayRecordWriter(batch_size, flush_interval_s)
    with ThreadPoolExecutor(max_workers=1, thread_name_prefix="relay-record-writer") as executor:
        future = executor.submit(writer.write_relay_records_until_closed, path)
        try:
            yield writer
        finally:
            writer.close_relay_record_queue()
            future.result()
