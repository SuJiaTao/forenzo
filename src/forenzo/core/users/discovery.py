import logging
from collections.abc import Sequence
from concurrent.futures import Future
from functools import partial

from forenzo.core.fetch.authors import fetch_author_events
from forenzo.core.fetch.constants import PROFILE_KIND
from forenzo.core.fetch.model import AuthorEventQuery, SamplerConfig, Sighting, SightingCallback
from forenzo.core.fetch.sample import sample_relays
from forenzo.core.network.host import submit_network_work
from forenzo.core.relays.model import RelayUrl
from forenzo.core.shared.cancellation import CancelToken
from forenzo.core.shared.keys import PubkeyHex
from forenzo.core.users.constants import HYDRATION_KINDS
from forenzo.core.users.model import UnresolvedAuthor
from forenzo.core.users.plans import build_hydration_plan
from forenzo.core.users.profile import is_bot_profile, read_event_kind
from forenzo.core.users.strategy import UserSampleStrategy, build_user_sample_strategy

_log = logging.getLogger(__name__)


def start_user_discovery(
    urls: Sequence[RelayUrl],
    indexers: Sequence[RelayUrl],
    config: SamplerConfig,
    known_keys: frozenset[PubkeyHex],
    on_sighting: SightingCallback,
    token: CancelToken,
) -> Future[tuple[UnresolvedAuthor, ...] | None]:
    return submit_network_work(partial(discover_users, urls, indexers, config, known_keys, on_sighting, token), token)


async def discover_users(
    urls: Sequence[RelayUrl],
    indexers: Sequence[RelayUrl],
    config: SamplerConfig,
    known_keys: frozenset[PubkeyHex],
    on_sighting: SightingCallback,
    token: CancelToken,
) -> tuple[UnresolvedAuthor, ...]:
    strategy = build_user_sample_strategy(config.crawl)
    await sample_relays(urls, config, strategy, known_keys, on_sighting, token)
    missing = [author for author in strategy.find_missing_authors() if author not in known_keys]
    hydrated_profiles: set[PubkeyHex] = set()
    if missing and indexers and not token.is_soft_cancel_requested:
        hydrated_profiles = await _hydrate_missing_authors(missing, indexers, config, strategy, on_sighting, token)
    return strategy.find_unresolved_authors(hydrated_profiles | known_keys)


async def _hydrate_missing_authors(
    missing: Sequence[PubkeyHex],
    indexers: Sequence[RelayUrl],
    config: SamplerConfig,
    strategy: UserSampleStrategy,
    on_sighting: SightingCallback,
    token: CancelToken,
) -> set[PubkeyHex]:
    query = AuthorEventQuery(HYDRATION_KINDS, len(HYDRATION_KINDS), None)
    fetched = await fetch_author_events(build_hydration_plan(missing, indexers), query, config.crawl, token)
    hydrated = [event for event in fetched if not is_bot_profile(event.raw_json)]
    for event in sorted(hydrated, key=lambda event: read_event_kind(event.raw_json) != PROFILE_KIND):
        on_sighting(Sighting(event.author, strategy.find_author_relay(event.author), event.raw_json))
    _log.info("hydration: %d missing authors, %d events", len(missing), len(hydrated))
    return {event.author for event in fetched if read_event_kind(event.raw_json) == PROFILE_KIND}
