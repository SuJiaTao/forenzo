import secrets
from collections.abc import Mapping, Sequence

from forenzo.core.events.constants import OUTBOX_AUTHOR_CHUNK
from forenzo.core.events.model import OutboxRequest
from forenzo.core.relays.model import RelayRecord, RelayUrl
from forenzo.core.shared.keys import PubkeyHex
from forenzo.core.users.constants import DEEP_RELAY_SHARE, SHALLOW_RELAY_DEPTH


def select_sample_relay_urls(records: Mapping[RelayUrl, RelayRecord], count: int) -> list[RelayUrl]:
    shuffler = secrets.SystemRandom()
    shallow = [url for url, record in records.items() if record.depth <= SHALLOW_RELAY_DEPTH]
    deep = [url for url, record in records.items() if record.depth > SHALLOW_RELAY_DEPTH]
    shuffler.shuffle(shallow)
    shuffler.shuffle(deep)
    deep_count = min(len(deep), max(round(count * DEEP_RELAY_SHARE), count - len(shallow)))
    selected = deep[:deep_count] + shallow[: count - deep_count]
    shuffler.shuffle(selected)
    return selected


def build_hydration_plan(pubkeys: Sequence[PubkeyHex], indexers: Sequence[RelayUrl]) -> tuple[OutboxRequest, ...]:
    return tuple(
        OutboxRequest(url, tuple(pubkeys[start : start + OUTBOX_AUTHOR_CHUNK]))
        for url in indexers
        for start in range(0, len(pubkeys), OUTBOX_AUTHOR_CHUNK)
    )
