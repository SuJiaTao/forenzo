import asyncio
import contextlib
import time
from dataclasses import dataclass

from forenzo.core.directory.crawler.url import extract_host
from forenzo.core.directory.model import RelayUrl


@dataclass(slots=True)
class _HostState:
    next_allowed: float = 0.0
    failures: int = 0
    timeouts: int = 0


class HostScheduler:
    def __init__(self, min_interval_s: float, base_backoff_s: float, max_backoff_s: float, max_host_timeouts: int, interrupt: asyncio.Event) -> None:
        self._min_interval_s = min_interval_s
        self._base_backoff_s = base_backoff_s
        self._max_backoff_s = max_backoff_s
        self._max_host_timeouts = max_host_timeouts
        self._interrupt = interrupt
        self._hosts: dict[str, _HostState] = {}

    async def wait_for_host_slot(self, url: RelayUrl) -> None:
        state = self._get_host_state(url)
        now = time.monotonic()
        slot = max(now, state.next_allowed)
        state.next_allowed = slot + self._min_interval_s
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(self._interrupt.wait(), slot - now)

    def record_host_success(self, url: RelayUrl) -> None:
        state = self._get_host_state(url)
        state.failures = 0
        state.timeouts = 0

    def record_host_failure(self, url: RelayUrl, *, timed_out: bool) -> None:
        state = self._get_host_state(url)
        state.failures += 1
        state.timeouts = state.timeouts + 1 if timed_out else 0
        backoff = min(self._max_backoff_s, self._base_backoff_s * state.failures**2)
        state.next_allowed = max(state.next_allowed, time.monotonic() + backoff)

    def is_host_unreachable(self, url: RelayUrl) -> bool:
        return self._get_host_state(url).timeouts >= self._max_host_timeouts

    def _get_host_state(self, url: RelayUrl) -> _HostState:
        return self._hosts.setdefault(extract_host(url), _HostState())
