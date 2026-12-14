from collections import Counter
from collections.abc import Collection, Iterable

from forenzo.core.events.constants import OUTBOX_AUTHOR_CHUNK, OUTBOX_RELAYS_PER_AUTHOR
from forenzo.core.events.model import OutboxRequest
from forenzo.core.relays.model import RelayUrl
from forenzo.core.shared.keys import PubkeyHex
from forenzo.core.users.model import UserRecord
from forenzo.core.users.relay_lists import read_outbox_relay_urls


def build_outbox_plan(records: Iterable[UserRecord], available: Collection[RelayUrl]) -> tuple[OutboxRequest, ...]:
    candidates = {record.pubkey: urls for record in records if (urls := _select_candidate_relay_urls(record, available))}
    authors_by_relay = _cover_author_relays(candidates)
    return tuple(
        OutboxRequest(url, tuple(authors[start : start + OUTBOX_AUTHOR_CHUNK]))
        for url, authors in authors_by_relay.items()
        for start in range(0, len(authors), OUTBOX_AUTHOR_CHUNK)
    )


def _select_candidate_relay_urls(record: UserRecord, available: Collection[RelayUrl]) -> list[RelayUrl]:
    outbox = [url for url in read_outbox_relay_urls(record.relay_list_jsons) if url in available]
    return outbox or [url for url in record.relay_urls if url in available]


def _cover_author_relays(candidates: dict[PubkeyHex, list[RelayUrl]]) -> dict[RelayUrl, list[PubkeyHex]]:
    needs = {pubkey: min(OUTBOX_RELAYS_PER_AUTHOR, len(urls)) for pubkey, urls in candidates.items()}
    authors_by_relay: dict[RelayUrl, list[PubkeyHex]] = {}
    while needs:
        counts = Counter(url for pubkey in needs for url in candidates[pubkey])
        url = counts.most_common(1)[0][0]
        covered = [pubkey for pubkey in needs if url in candidates[pubkey]]
        authors_by_relay[url] = covered
        for pubkey in covered:
            candidates[pubkey].remove(url)
            needs[pubkey] -= 1
            if needs[pubkey] == 0:
                del needs[pubkey]
    return authors_by_relay
