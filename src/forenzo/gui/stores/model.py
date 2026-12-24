from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class StoreChange[K]:
    upserted: frozenset[K] = frozenset()
    removed: frozenset[K] = frozenset()
    cleared: bool = False
