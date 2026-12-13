from forenzo.core.directory.model import CrawlEvent, CrawlStopPredicate, NodeDiscovered, RelayUrl
from forenzo.core.directory.refresh.model import RefreshConfig


def build_refresh_stop_predicate(config: RefreshConfig, known_urls: frozenset[RelayUrl]) -> CrawlStopPredicate:
    new_relays = 0

    def should_stop_refresh(event: CrawlEvent) -> bool:
        nonlocal new_relays
        if isinstance(event, NodeDiscovered) and event.url not in known_urls:
            new_relays += 1
        return config.new_relay_goal is not None and new_relays >= config.new_relay_goal

    return should_stop_refresh
