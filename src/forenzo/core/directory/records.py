import dataclasses

from forenzo.core.directory.model import CrawlEvent, NodeDiscovered, NodeFetched, NodeInfoFetched, RelayCheck, RelayRecord, RelayUrl


def apply_crawl_event_to_records(records: dict[RelayUrl, RelayRecord], event: CrawlEvent, now: int) -> RelayRecord | None:
    match event:
        case NodeDiscovered() if event.url not in records:
            record = RelayRecord(event.url, now, event.depth, event.parent, event.via, None, None)
        case NodeDiscovered() if event.depth < records[event.url].depth:
            record = dataclasses.replace(records[event.url], depth=event.depth, parent=event.parent, via=event.via)
        case NodeFetched():
            check = RelayCheck(now, event.status, event.event_count, event.attempts, event.reason, event.auth_challenged)
            previous = records[event.url]
            record = dataclasses.replace(previous, check=check, explored_at=now if event.explored else previous.explored_at)
        case NodeInfoFetched() if event.info is not None:
            record = dataclasses.replace(records[event.url], info=event.info)
        case _:
            return None
    records[record.url] = record
    return record
