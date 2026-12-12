from collections.abc import Mapping
from dataclasses import dataclass
from typing import override

from forenzo.core.directory.model import RelayRecord, RelayUrl
from forenzo.core.directory.refresh.model import RefreshPlan


@dataclass(frozen=True, slots=True)
class SweepPlan(RefreshPlan):
    bootstrap_seeds: tuple[RelayUrl, ...]
    resume_unchecked: bool

    @property
    @override
    def max_depth(self) -> int | None:
        return None

    @override
    def select_refresh_seeds(self, records: Mapping[RelayUrl, RelayRecord], now: int) -> tuple[RelayUrl, ...]:
        unchecked = [url for url, record in records.items() if record.check is None] if self.resume_unchecked else []
        return tuple(dict.fromkeys([*self.bootstrap_seeds, *unchecked]))


@dataclass(frozen=True, slots=True)
class StalePlan(RefreshPlan):
    stale_after_s: int

    @property
    @override
    def max_depth(self) -> int | None:
        return 0

    @override
    def select_refresh_seeds(self, records: Mapping[RelayUrl, RelayRecord], now: int) -> tuple[RelayUrl, ...]:
        stale = [record for record in records.values() if record.check is None or record.check.checked_at < now - self.stale_after_s]
        stale.sort(key=lambda record: record.check.checked_at if record.check else 0)
        return tuple(record.url for record in stale)
