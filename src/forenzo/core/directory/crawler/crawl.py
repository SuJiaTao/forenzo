import asyncio
import logging
from collections.abc import AsyncIterator

from forenzo.core.directory.crawler.constants import (
    BASE_BACKOFF_S,
    CHILD_CAP,
    FETCH_TIMEOUT_S,
    LIST_TRUNCATE,
    MAX_RETRIES,
    MIN_INTERVAL_S,
    NODE_CAP,
    SEEDS,
    WORKERS,
)
from forenzo.core.directory.crawler.fetch import fetch_relay_info, fetch_relay_lists
from forenzo.core.directory.crawler.scheduler import HostScheduler
from forenzo.core.directory.crawler.url import normalize_relay_url
from forenzo.core.directory.model import (
    CrawlConfig,
    CrawlEvent,
    CrawlFinished,
    FetchStatus,
    ListFetch,
    ListKind,
    NodeDiscovered,
    NodeFetched,
    NodeInfoFetched,
    RelayUrl,
)

_log = logging.getLogger(__name__)


def build_default_config() -> CrawlConfig:
    return CrawlConfig(
        seeds=tuple(url for raw in SEEDS if (url := normalize_relay_url(raw)) is not None),
        node_cap=NODE_CAP,
        list_truncate=LIST_TRUNCATE,
        child_cap=CHILD_CAP,
        fetch_timeout_s=FETCH_TIMEOUT_S,
        min_interval_s=MIN_INTERVAL_S,
        base_backoff_s=BASE_BACKOFF_S,
        max_retries=MAX_RETRIES,
        workers=WORKERS,
    )


async def crawl_relays(config: CrawlConfig) -> AsyncIterator[CrawlEvent]:
    run = _CrawlRun(config)
    for seed in config.seeds:
        run.discover_relay(seed, 0, None, None)
    workers = [asyncio.create_task(run.process_pending_relays()) for _ in range(config.workers)]
    finisher = asyncio.create_task(run.signal_finish_when_drained(workers))
    try:
        while (event := await run.next_crawl_event()) is not None:
            yield event
        for worker in workers:
            if worker.done() and (error := worker.exception()) is not None:
                raise error
        _log.info("crawl finished: %d nodes, %d dropped by cap", run.node_count, run.dropped_count)
        yield CrawlFinished(node_count=run.node_count, dropped_by_cap=run.dropped_count)
    finally:
        for task in (*workers, finisher):
            task.cancel()
        await asyncio.gather(*workers, finisher, return_exceptions=True)


class _CrawlRun:
    def __init__(self, config: CrawlConfig) -> None:
        self._config = config
        self._scheduler = HostScheduler(config.min_interval_s, config.base_backoff_s)
        self._seen: set[RelayUrl] = set()
        self._dropped: set[RelayUrl] = set()
        self._pending: asyncio.Queue[NodeDiscovered] = asyncio.Queue()
        self._events: asyncio.Queue[CrawlEvent | None] = asyncio.Queue()

    @property
    def node_count(self) -> int:
        return len(self._seen)

    @property
    def dropped_count(self) -> int:
        return len(self._dropped)

    async def next_crawl_event(self) -> CrawlEvent | None:
        return await self._events.get()

    def discover_relay(self, url: RelayUrl, depth: int, parent: RelayUrl | None, via: ListKind | None) -> bool:
        if url in self._seen or url in self._dropped:
            return False
        if len(self._seen) >= self._config.node_cap:
            self._dropped.add(url)
            _log.debug("node cap reached, dropping %s", url)
            return False
        node = NodeDiscovered(url=url, depth=depth, parent=parent, via=via)
        self._seen.add(url)
        self._events.put_nowait(node)
        self._pending.put_nowait(node)
        return True

    async def process_pending_relays(self) -> None:
        while True:
            node = await self._pending.get()
            try:
                await self._process_relay(node)
            finally:
                self._pending.task_done()

    async def signal_finish_when_drained(self, workers: list[asyncio.Task[None]]) -> None:
        joined = asyncio.create_task(self._pending.join())
        await asyncio.wait([joined, *workers], return_when=asyncio.FIRST_COMPLETED)
        joined.cancel()
        self._events.put_nowait(None)

    async def _process_relay(self, node: NodeDiscovered) -> None:
        info, (fetch, attempts) = await asyncio.gather(
            fetch_relay_info(node.url, self._config.fetch_timeout_s),
            self._fetch_relay_lists_with_retries(node.url),
        )
        _log.info("%s: %s, %d events, %d attempts %s", node.url, fetch.status.name, fetch.event_count, attempts, fetch.reason or "")
        self._events.put_nowait(NodeFetched(node.url, fetch.status, fetch.event_count, attempts, fetch.reason))
        self._events.put_nowait(NodeInfoFetched(node.url, info))
        for relay_list in fetch.lists:
            if relay_list.original_count > len(relay_list.urls):
                _log.info("list from %s has %d relays, using %d", relay_list.author, relay_list.original_count, len(relay_list.urls))
        candidates = ((url, relay_list.kind) for relay_list in fetch.lists for url in relay_list.urls)
        children = 0
        for url, via in candidates:
            if children >= self._config.child_cap:
                _log.info("%s: child cap of %d reached", node.url, self._config.child_cap)
                break
            if self.discover_relay(url, node.depth + 1, node.url, via):
                children += 1

    async def _fetch_relay_lists_with_retries(self, url: RelayUrl) -> tuple[ListFetch, int]:
        attempt = 1
        while True:
            await self._scheduler.wait_for_host_slot(url)
            result = await fetch_relay_lists(url, self._config.fetch_timeout_s, self._config.list_truncate)
            match result.status:
                case FetchStatus.GAVE_UP:
                    self._scheduler.record_host_failure(url)
                case FetchStatus.OK | FetchStatus.PARTIAL:
                    self._scheduler.record_host_success(url)
                case FetchStatus.REFUSED:
                    pass
            if result.status is not FetchStatus.GAVE_UP or attempt >= self._config.max_retries:
                return result, attempt
            _log.info("%s: %s, retrying (attempt %d/%d)", url, result.reason, attempt, self._config.max_retries)
            attempt += 1
