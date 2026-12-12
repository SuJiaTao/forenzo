import asyncio
import logging
import time
from collections.abc import Iterator, Sequence
from concurrent.futures import Future, ThreadPoolExecutor
from functools import partial

import nostr_sdk as ns

from forenzo.core.directory.crawler.constants import HOST_UNREACHABLE_REASON, TIMEOUT_REASON
from forenzo.core.directory.crawler.crawl import build_default_config
from forenzo.core.directory.crawler.fetch import is_transient_error, open_relay_reader
from forenzo.core.directory.crawler.scheduler import HostScheduler
from forenzo.core.directory.model import RelayUrl
from forenzo.core.sampler.constants import EVENTS_PER_RELAY, MAX_SAMPLED_RELAYS, SAMPLE_KINDS, SAMPLE_TARGET, SAMPLE_WINDOW_S, SAMPLE_WORKERS
from forenzo.core.sampler.model import EventSighting, EventSightingCallback, SamplerConfig
from forenzo.core.shared.cancellation import CancelToken, run_until_cancelled

_log = logging.getLogger(__name__)


def build_default_sampler_config() -> SamplerConfig:
    return SamplerConfig(
        kinds=SAMPLE_KINDS,
        window_s=SAMPLE_WINDOW_S,
        events_per_relay=EVENTS_PER_RELAY,
        target=SAMPLE_TARGET,
        max_relays=MAX_SAMPLED_RELAYS,
        workers=SAMPLE_WORKERS,
        crawl=build_default_config(),
    )


def start_event_sampling(urls: Sequence[RelayUrl], config: SamplerConfig, on_sighting: EventSightingCallback, token: CancelToken) -> Future[None]:
    executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="event-sampler")
    future = executor.submit(run_until_cancelled, partial(sample_relay_events, urls, config, on_sighting, token), token)
    executor.shutdown(wait=False)
    return future


async def sample_relay_events(urls: Sequence[RelayUrl], config: SamplerConfig, on_sighting: EventSightingCallback, token: CancelToken) -> None:
    run = _SampleRun(config, on_sighting, token)
    pending = iter(urls[: config.max_relays])
    await asyncio.gather(*(run.sample_pending_relays(pending) for _ in range(config.workers)))
    _log.info("sampling finished: %d unique events, %d forged", run.unique_count, run.forged_count)


class _SampleRun:
    def __init__(self, config: SamplerConfig, on_sighting: EventSightingCallback, token: CancelToken) -> None:
        self._config = config
        self._on_sighting = on_sighting
        self._token = token
        self._stopping = asyncio.Event()
        token.add_soft_cancel_callback(self._stopping.set)
        crawl = config.crawl
        self._scheduler = HostScheduler(crawl.min_interval_s, crawl.base_backoff_s, crawl.max_backoff_s, crawl.max_host_timeouts, self._stopping)
        self._query = (
            ns.Filter()
            .kinds([ns.Kind(kind) for kind in config.kinds])
            .since(ns.Timestamp.from_secs(int(time.time()) - config.window_s))
            .limit(config.events_per_relay)
        )
        self._seen_ids: set[str] = set()
        self._forged = 0

    @property
    def unique_count(self) -> int:
        return len(self._seen_ids)

    @property
    def forged_count(self) -> int:
        return self._forged

    @property
    def is_stopping(self) -> bool:
        return self._stopping.is_set() or self._token.is_soft_cancel_requested

    async def sample_pending_relays(self, pending: Iterator[RelayUrl]) -> None:
        while not self.is_stopping and (url := next(pending, None)) is not None:
            await self._sample_relay(url)

    async def _sample_relay(self, url: RelayUrl) -> None:
        if self._scheduler.is_host_unreachable(url):
            _log.info("%s: skipped, %s", url, HOST_UNREACHABLE_REASON)
            return
        events: list[ns.Event] = []
        async with open_relay_reader(url) as reader:
            await self._scheduler.wait_for_host_slot(url)
            error = await reader.connect_to_relay(self._config.crawl.connect_timeout_s)
            if error is None:
                await self._scheduler.wait_for_host_slot(url)
                events, error = await reader.fetch_event_page(self._query, self._config.crawl.page_timeout_s)
        self._record_host_outcome(url, events, error)
        new, forged = self._emit_event_sightings(url, events)
        _log.info("%s: %d events, %d new, %d forged%s", url, len(events), new, forged, f", {error}" if error else "")

    def _record_host_outcome(self, url: RelayUrl, events: list[ns.Event], error: str | None) -> None:
        if error is None or events:
            self._scheduler.record_host_success(url)
        elif is_transient_error(error):
            self._scheduler.record_host_failure(url, timed_out=error == TIMEOUT_REASON)

    def _emit_event_sightings(self, url: RelayUrl, events: list[ns.Event]) -> tuple[int, int]:
        new = forged = 0
        for event in events:
            if not event.verify():
                forged += 1
                continue
            event_id = event.id().to_hex()
            if event_id not in self._seen_ids:
                if len(self._seen_ids) >= self._config.target:
                    continue
                self._seen_ids.add(event_id)
                new += 1
            self._on_sighting(EventSighting(event_id, url, event.as_json()))
        self._forged += forged
        if len(self._seen_ids) >= self._config.target:
            self._stopping.set()
        return new, forged
