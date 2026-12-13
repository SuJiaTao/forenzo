import asyncio
import logging
from collections.abc import Sequence
from concurrent.futures import Future
from functools import partial

import nostr_sdk as ns

from forenzo.core.directory.crawler.constants import HOST_UNREACHABLE_REASON
from forenzo.core.directory.crawler.crawl import build_default_config
from forenzo.core.directory.crawler.fetch import is_transient_error
from forenzo.core.directory.crawler.scheduler import HostScheduler
from forenzo.core.directory.model import RelayUrl
from forenzo.core.network.constants import TIMEOUT_REASON
from forenzo.core.network.host import submit_network_work
from forenzo.core.network.relay_reader import open_relay_reader
from forenzo.core.sampler.constants import MAX_SAMPLED_RELAYS, SAMPLE_TARGET, SAMPLE_WORKERS
from forenzo.core.sampler.model import SampleFetcher, SamplerConfig, SampleStrategy, Sighting, SightingCallback
from forenzo.core.shared.cancellation import CancelToken
from forenzo.core.shared.workers import drain_work_queue

_log = logging.getLogger(__name__)


def build_default_sampler_config() -> SamplerConfig:
    return SamplerConfig(
        target=SAMPLE_TARGET,
        max_relays=MAX_SAMPLED_RELAYS,
        workers=SAMPLE_WORKERS,
        crawl=build_default_config(),
    )


def start_relay_sampling(
    urls: Sequence[RelayUrl],
    config: SamplerConfig,
    strategy: SampleStrategy,
    known_keys: frozenset[str],
    on_sighting: SightingCallback,
    token: CancelToken,
) -> Future[None]:
    return submit_network_work(partial(sample_relays, urls, config, strategy, known_keys, on_sighting, token), token)


async def sample_relays(
    urls: Sequence[RelayUrl],
    config: SamplerConfig,
    strategy: SampleStrategy,
    known_keys: frozenset[str],
    on_sighting: SightingCallback,
    token: CancelToken,
) -> None:
    run = _SampleRun(config, strategy, known_keys, on_sighting, token)
    pending: asyncio.Queue[RelayUrl] = asyncio.Queue()
    for url in urls[: config.max_relays]:
        pending.put_nowait(url)
    await drain_work_queue(pending, run.sample_pending_relay, config.workers)
    if not run.is_stopping:
        await run.sample_followup_relays()
    _log.info("sampling finished: %d unique samples, %d new, %d forged", run.unique_count, run.new_count, run.forged_count)


class _SampleRun:
    def __init__(
        self, config: SamplerConfig, strategy: SampleStrategy, known_keys: frozenset[str], on_sighting: SightingCallback, token: CancelToken
    ) -> None:
        self._config = config
        self._strategy = strategy
        self._known_keys = known_keys
        self._on_sighting = on_sighting
        self._token = token
        self._stopping = asyncio.Event()
        token.add_soft_cancel_callback(self._stopping.set)
        crawl = config.crawl
        self._scheduler = HostScheduler(crawl.min_interval_s, crawl.base_backoff_s, crawl.max_backoff_s, crawl.max_host_timeouts, self._stopping)
        self._seen_keys: set[str] = set()
        self._new_count = 0
        self._forged = 0

    @property
    def unique_count(self) -> int:
        return len(self._seen_keys)

    @property
    def new_count(self) -> int:
        return self._new_count

    @property
    def forged_count(self) -> int:
        return self._forged

    @property
    def is_stopping(self) -> bool:
        return self._stopping.is_set() or self._token.is_soft_cancel_requested

    async def sample_pending_relay(self, url: RelayUrl) -> None:
        if not self.is_stopping:
            await self._sample_relay(url, self._strategy.fetch_relay_samples)

    async def sample_followup_relays(self) -> None:
        for url in self._strategy.followup_urls:
            if self.is_stopping:
                return
            await self._sample_relay(url, self._strategy.fetch_followup_samples)

    async def _sample_relay(self, url: RelayUrl, fetch: SampleFetcher) -> None:
        if self._scheduler.is_host_unreachable(url):
            _log.info("%s: skipped, %s", url, HOST_UNREACHABLE_REASON)
            return
        events: list[ns.Event] = []
        async with open_relay_reader(url) as reader:
            await self._scheduler.wait_for_host_slot(url)
            error = await reader.connect_to_relay(self._config.crawl.connect_timeout_s)
            if error is None:
                events, error = await fetch(url, reader, partial(self._scheduler.wait_for_host_slot, url))
        self._record_host_outcome(url, events, error)
        new, forged = self._emit_sightings(url, events)
        _log.info("%s: %d samples, %d new, %d forged%s", url, len(events), new, forged, f", {error}" if error else "")

    def _record_host_outcome(self, url: RelayUrl, events: list[ns.Event], error: str | None) -> None:
        if error is None or events:
            self._scheduler.record_host_success(url)
        elif is_transient_error(error):
            self._scheduler.record_host_failure(url, timed_out=error == TIMEOUT_REASON)

    def _emit_sightings(self, url: RelayUrl, events: list[ns.Event]) -> tuple[int, int]:
        new = forged = 0
        for event in events:
            if not event.verify():
                forged += 1
                continue
            key = self._strategy.read_sample_key(event)
            if key not in self._seen_keys:
                counts = key not in self._known_keys
                if counts and self._new_count >= self._config.target:
                    continue
                self._seen_keys.add(key)
                new += counts
                self._new_count += counts
            self._on_sighting(Sighting(key, url, event.as_json()))
        self._forged += forged
        if self._new_count >= self._config.target:
            self._stopping.set()
        return new, forged
