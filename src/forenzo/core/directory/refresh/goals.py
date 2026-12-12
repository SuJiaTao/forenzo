import time

from forenzo.core.directory.model import CrawlEvent, CrawlStopPredicate, FetchStatus, NodeDiscovered, NodeFetched, RelayUrl
from forenzo.core.directory.refresh.model import RefreshConfig


def build_refresh_stop_predicate(config: RefreshConfig, known_urls: frozenset[RelayUrl]) -> CrawlStopPredicate:
    deadline = None if config.time_budget_s is None else time.monotonic() + config.time_budget_s
    new_relays = 0
    ok_relays = 0

    def should_stop_refresh(event: CrawlEvent) -> bool:
        nonlocal new_relays, ok_relays
        match event:
            case NodeDiscovered() if event.url not in known_urls:
                new_relays += 1
            case NodeFetched() if event.status is FetchStatus.OK:
                ok_relays += 1
            case _:
                pass
        return (
            _is_goal_reached(new_relays, config.new_relay_goal)
            or _is_goal_reached(ok_relays, config.ok_relay_goal)
            or (deadline is not None and time.monotonic() >= deadline)
        )

    return should_stop_refresh


def _is_goal_reached(count: int, goal: int | None) -> bool:
    return goal is not None and count >= goal
