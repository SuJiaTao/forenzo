import secrets
from collections.abc import Mapping
from dataclasses import dataclass
from typing import override

from forenzo.core.directory.model import RelayRecord, RelayUrl, RelayVerdict, UsabilityRules
from forenzo.core.directory.refresh.model import RefreshPlan
from forenzo.core.directory.usability import classify_relay_usability


@dataclass(frozen=True, slots=True)
class SeedPlan(RefreshPlan):
    bootstrap_seeds: tuple[RelayUrl, ...]
    sample_size: int
    rules: UsabilityRules

    @property
    @override
    def max_depth(self) -> int | None:
        return None

    @override
    def select_refresh_seeds(self, records: Mapping[RelayUrl, RelayRecord], now: int) -> tuple[RelayUrl, ...]:
        available = [url for url, record in records.items() if classify_relay_usability(record, self.rules) is RelayVerdict.AVAILABLE]
        sample = secrets.SystemRandom().sample(available, min(self.sample_size, len(available)))
        return tuple(dict.fromkeys([*self.bootstrap_seeds, *sample]))


@dataclass(frozen=True, slots=True)
class DrainPlan(RefreshPlan):
    rules: UsabilityRules

    @property
    @override
    def max_depth(self) -> int | None:
        return 0

    @override
    def select_refresh_seeds(self, records: Mapping[RelayUrl, RelayRecord], now: int) -> tuple[RelayUrl, ...]:
        return tuple(url for url, record in records.items() if classify_relay_usability(record, self.rules) is RelayVerdict.PENDING)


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
