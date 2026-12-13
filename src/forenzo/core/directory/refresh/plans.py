import secrets
from collections.abc import Mapping
from dataclasses import dataclass
from typing import override

from forenzo.core.directory.model import RelayDepths, RelayRecord, RelayUrl, RelayVerdict, UsabilityRules
from forenzo.core.directory.refresh.model import RefreshPlan
from forenzo.core.directory.usability import classify_relay_usability


@dataclass(frozen=True, slots=True)
class SeedPlan(RefreshPlan):
    bootstrap_seeds: tuple[RelayUrl, ...]
    sample_size: int
    rules: UsabilityRules

    @property
    @override
    def max_hops(self) -> int | None:
        return None

    @override
    def select_refresh_seeds(self, records: Mapping[RelayUrl, RelayRecord], now: int) -> RelayDepths:
        available = [record for record in records.values() if classify_relay_usability(record, self.rules) is RelayVerdict.AVAILABLE]
        sample = secrets.SystemRandom().sample(available, min(self.sample_size, len(available)))
        return {record.url: record.depth for record in sample} | dict.fromkeys(self.bootstrap_seeds, 0)


@dataclass(frozen=True, slots=True)
class DrainPlan(RefreshPlan):
    rules: UsabilityRules
    limit: int | None

    @property
    @override
    def max_hops(self) -> int | None:
        return 0

    @override
    def select_refresh_seeds(self, records: Mapping[RelayUrl, RelayRecord], now: int) -> RelayDepths:
        pending = [(url, record.depth) for url, record in records.items() if classify_relay_usability(record, self.rules) is RelayVerdict.PENDING]
        return dict(pending[: self.limit])


@dataclass(frozen=True, slots=True)
class HealthPlan(RefreshPlan):
    core_depth: int
    core_recheck_s: int
    other_recheck_s: int
    unusable_recheck_s: int
    rules: UsabilityRules
    limit: int | None

    @property
    @override
    def max_hops(self) -> int | None:
        return 0

    @override
    def select_refresh_seeds(self, records: Mapping[RelayUrl, RelayRecord], now: int) -> RelayDepths:
        due: list[RelayRecord] = []
        for record in records.values():
            verdict = classify_relay_usability(record, self.rules)
            if (
                record.check is not None
                and verdict is not RelayVerdict.PENDING
                and record.check.checked_at < now - self._pick_recheck_interval(record, verdict)
            ):
                due.append(record)
        due.sort(key=lambda record: record.check.checked_at if record.check else 0)
        return {record.url: record.depth for record in due[: self.limit]}

    def _pick_recheck_interval(self, record: RelayRecord, verdict: RelayVerdict) -> int:
        if verdict is RelayVerdict.UNUSABLE:
            return self.unusable_recheck_s
        return self.core_recheck_s if record.depth <= self.core_depth else self.other_recheck_s


@dataclass(frozen=True, slots=True)
class FrontierPlan(RefreshPlan):
    sample_size: int
    depth_bias: float
    rules: UsabilityRules

    @property
    @override
    def max_hops(self) -> int | None:
        return None

    @override
    def select_refresh_seeds(self, records: Mapping[RelayUrl, RelayRecord], now: int) -> RelayDepths:
        random = secrets.SystemRandom()
        frontier = [
            record
            for record in records.values()
            if record.explored_at is None and classify_relay_usability(record, self.rules) is RelayVerdict.AVAILABLE
        ]
        random.shuffle(frontier)
        frontier.sort(key=lambda record: record.depth, reverse=True)
        deep_count = round(min(self.sample_size, len(frontier)) * self.depth_bias)
        rest = frontier[deep_count:]
        picked = [*frontier[:deep_count], *random.sample(rest, min(self.sample_size - deep_count, len(rest)))]
        return {record.url: record.depth for record in picked}
