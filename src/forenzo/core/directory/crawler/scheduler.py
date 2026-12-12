import asyncio
import time
from dataclasses import dataclass

from forenzo.core.directory.crawler.url import extract_host
from forenzo.core.directory.model import RelayUrl


@dataclass(slots=True)
class _HostState:
    next_allowed: float = 0.0
    failures: int = 0


class HostScheduler:
    def __init__(self, min_interval_s: float, base_backoff_s: float) -> None:
        self._min_interval_s = min_interval_s
        self._base_backoff_s = base_backoff_s
        self._hosts: dict[str, _HostState] = {}

    async def wait_for_host_slot(self, url: RelayUrl) -> None:
        state = self._get_host_state(url)
        now = time.monotonic()
        slot = max(now, state.next_allowed)
        state.next_allowed = slot + self._min_interval_s
        await asyncio.sleep(slot - now)

    def record_host_success(self, url: RelayUrl) -> None:
        self._get_host_state(url).failures = 0

    def record_host_failure(self, url: RelayUrl) -> None:
        state = self._get_host_state(url)
        state.failures += 1
        state.next_allowed = max(state.next_allowed, time.monotonic() + self._base_backoff_s * state.failures**2)

    def _get_host_state(self, url: RelayUrl) -> _HostState:
        return self._hosts.setdefault(extract_host(url), _HostState())
