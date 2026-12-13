import asyncio
import logging
from collections.abc import AsyncGenerator, Iterable

from forenzo.core.directory.crawler.constants import (
    BASE_BACKOFF_S,
    CONNECT_TIMEOUT_S,
    HOST_UNREACHABLE_REASON,
    LIST_PAGE_SIZE,
    MAX_BACKOFF_S,
    MAX_HOST_TIMEOUTS,
    MAX_PAGES_PER_RELAY,
    MAX_RETRIES,
    MAX_TIMEOUT_RETRIES,
    MIN_INTERVAL_S,
    NIP11_TIMEOUT_S,
    NODE_CAP,
    PAGE_TIMEOUT_S,
    SATURATION_PAGES,
    WORKERS,
)
from forenzo.core.directory.crawler.fetch import fetch_relay_info, fetch_relay_list_page, is_transient_error
from forenzo.core.directory.crawler.scheduler import HostScheduler
from forenzo.core.directory.model import (
    CrawlConfig,
    CrawlEvent,
    CrawlFinished,
    CrawlStopPredicate,
    FetchStatus,
    ListFetch,
    ListKind,
    ListPage,
    NodeDiscovered,
    NodeFetched,
    NodeInfoFetched,
    NodeStarted,
    RelayUrl,
    StopReason,
)
from forenzo.core.network.constants import TIMEOUT_REASON
from forenzo.core.network.relay_reader import RelayReader, open_relay_reader
from forenzo.core.shared.cancellation import CancelToken

_log = logging.getLogger(__name__)


def build_default_config() -> CrawlConfig:
    return CrawlConfig(
        node_cap=NODE_CAP,
        list_page_size=LIST_PAGE_SIZE,
        saturation_pages=SATURATION_PAGES,
        max_pages_per_relay=MAX_PAGES_PER_RELAY,
        connect_timeout_s=CONNECT_TIMEOUT_S,
        page_timeout_s=PAGE_TIMEOUT_S,
        nip11_timeout_s=NIP11_TIMEOUT_S,
        min_interval_s=MIN_INTERVAL_S,
        base_backoff_s=BASE_BACKOFF_S,
        max_backoff_s=MAX_BACKOFF_S,
        max_retries=MAX_RETRIES,
        max_timeout_retries=MAX_TIMEOUT_RETRIES,
        max_host_timeouts=MAX_HOST_TIMEOUTS,
        workers=WORKERS,
    )


def never_stop_crawl(_event: CrawlEvent) -> bool:
    return False


async def crawl_relays(
    config: CrawlConfig,
    seeds: Iterable[RelayUrl],
    max_depth: int | None,
    should_stop: CrawlStopPredicate = never_stop_crawl,
    token: CancelToken | None = None,
) -> AsyncGenerator[CrawlEvent]:
    run = _CrawlRun(config, max_depth, should_stop, token or CancelToken())
    for seed in seeds:
        run.discover_relay(seed, 0, None, None)
    workers = [asyncio.create_task(run.process_pending_relays()) for _ in range(config.workers)]
    finisher = asyncio.create_task(run.signal_finish_when_drained(workers))
    try:
        while (event := await run.next_crawl_event()) is not None:
            yield event
        for worker in workers:
            if worker.done() and (error := worker.exception()) is not None:
                raise error
        _log.info(
            "crawl finished (%s): %d nodes, %d dropped by cap, %d aborted", run.stop_reason.name, run.node_count, run.dropped_count, run.aborted_count
        )
        yield CrawlFinished(run.node_count, run.dropped_count, run.aborted_count, run.stop_reason)
    finally:
        for task in (*workers, finisher):
            task.cancel()
        await asyncio.gather(*workers, finisher, return_exceptions=True)


class _CrawlRun:
    def __init__(self, config: CrawlConfig, max_depth: int | None, should_stop: CrawlStopPredicate, token: CancelToken) -> None:
        self._config = config
        self._max_depth = max_depth
        self._should_stop = should_stop
        self._token = token
        self._goal_reached = False
        self._aborted = 0
        self._stopping = asyncio.Event()
        token.add_soft_cancel_callback(self._stopping.set)
        self._scheduler = HostScheduler(config.min_interval_s, config.base_backoff_s, config.max_backoff_s, config.max_host_timeouts, self._stopping)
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

    @property
    def aborted_count(self) -> int:
        return self._aborted

    @property
    def is_stopping(self) -> bool:
        return self._goal_reached or self._token.is_soft_cancel_requested

    @property
    def stop_reason(self) -> StopReason:
        if self._goal_reached:
            return StopReason.GOAL_REACHED
        if self._token.is_soft_cancel_requested:
            return StopReason.REQUESTED
        return StopReason.EXHAUSTED

    async def next_crawl_event(self) -> CrawlEvent | None:
        return await self._events.get()

    def discover_relay(self, url: RelayUrl, depth: int, parent: RelayUrl | None, via: ListKind | None) -> bool:
        if self._max_depth is not None and depth > self._max_depth:
            return False
        if url in self._seen or url in self._dropped:
            return False
        if len(self._seen) >= self._config.node_cap:
            self._dropped.add(url)
            _log.debug("node cap reached, dropping %s", url)
            return False
        node = NodeDiscovered(url=url, depth=depth, parent=parent, via=via)
        self._seen.add(url)
        self._emit_crawl_event(node)
        self._pending.put_nowait(node)
        return True

    async def process_pending_relays(self) -> None:
        while True:
            node = await self._pending.get()
            try:
                if self.is_stopping:
                    self._aborted += 1
                else:
                    await self._process_relay(node)
            finally:
                self._pending.task_done()

    async def signal_finish_when_drained(self, workers: list[asyncio.Task[None]]) -> None:
        joined = asyncio.create_task(self._pending.join())
        await asyncio.wait([joined, *workers], return_when=asyncio.FIRST_COMPLETED)
        joined.cancel()
        self._events.put_nowait(None)

    async def _process_relay(self, node: NodeDiscovered) -> None:
        self._emit_crawl_event(NodeStarted(node.url))
        if self._scheduler.is_host_unreachable(node.url):
            info, fetch, auth_challenged = None, self._build_failed_list_fetch(0, 0, HOST_UNREACHABLE_REASON), False
        else:
            info, (fetch, auth_challenged) = await asyncio.gather(
                fetch_relay_info(node.url, self._config.nip11_timeout_s),
                self._crawl_relay_lists(node),
            )
        auth_text = ", auth challenged" if auth_challenged else ""
        _log.info(
            "%s: %s, %d events, %d attempts%s %s", node.url, fetch.status.name, fetch.event_count, fetch.attempts, auth_text, fetch.reason or ""
        )
        self._emit_crawl_event(NodeInfoFetched(node.url, info))
        self._emit_crawl_event(NodeFetched(node.url, fetch.status, fetch.event_count, fetch.attempts, fetch.reason, auth_challenged))

    def _emit_crawl_event(self, event: CrawlEvent) -> None:
        self._events.put_nowait(event)
        if not self._goal_reached and self._should_stop(event):
            self._goal_reached = True
            self._stopping.set()
            _log.info("crawl goal reached")

    async def _crawl_relay_lists(self, node: NodeDiscovered) -> tuple[ListFetch, bool]:
        async with open_relay_reader(node.url) as reader:
            attempts, error = await self._connect_to_relay_with_retries(node.url, reader)
            if error is not None:
                return self._build_failed_list_fetch(0, attempts, error), reader.auth_challenged
            return await self._page_relay_lists(node, reader, attempts), reader.auth_challenged

    async def _connect_to_relay_with_retries(self, url: RelayUrl, reader: RelayReader) -> tuple[int, str | None]:
        attempt = 1
        await self._scheduler.wait_for_host_slot(url)
        while True:
            error = await reader.connect_to_relay(self._config.connect_timeout_s)
            if error is None:
                return attempt, None
            if not is_transient_error(error):
                return attempt, error
            self._scheduler.record_host_failure(url, timed_out=error == TIMEOUT_REASON)
            retries = self._select_retry_limit(error)
            if attempt > retries:
                return attempt, error
            _log.info("%s: connect %s, retrying (retry %d/%d)", url, error, attempt, retries)
            await self._scheduler.wait_for_host_slot(url)
            if self.is_stopping or self._scheduler.is_host_unreachable(url):
                return attempt, error
            attempt += 1

    async def _page_relay_lists(self, node: NodeDiscovered, reader: RelayReader, attempts: int) -> ListFetch:
        seen_ids: set[str] = set()
        until: int | None = None
        dry_pages = 0
        for _ in range(self._config.max_pages_per_relay):
            if self.is_stopping:
                _log.info("%s: stopped after %d events", node.url, len(seen_ids))
                return ListFetch(FetchStatus.STOPPED, len(seen_ids), attempts, None)
            page, page_attempts = await self._fetch_relay_list_page_with_retries(node.url, reader, until)
            attempts += page_attempts
            new_ids = page.event_ids - seen_ids
            seen_ids |= new_ids
            new_lists = [relay_list for relay_list in page.lists if relay_list.event_id in new_ids]
            discovered = [self.discover_relay(url, node.depth + 1, node.url, relay_list.kind) for relay_list in new_lists for url in relay_list.urls]
            dry_pages = 0 if any(discovered) else dry_pages + 1
            if page.error is not None:
                return self._build_failed_list_fetch(len(seen_ids), attempts, page.error)
            if not new_ids:
                _log.info("%s: exhausted after %d events", node.url, len(seen_ids))
                return ListFetch(FetchStatus.OK, len(seen_ids), attempts, None)
            if dry_pages >= self._config.saturation_pages:
                _log.info("%s: saturated after %d events", node.url, len(seen_ids))
                return ListFetch(FetchStatus.OK, len(seen_ids), attempts, None)
            until = page.oldest
        _log.info("%s: page limit reached after %d events", node.url, len(seen_ids))
        return ListFetch(FetchStatus.OK, len(seen_ids), attempts, None)

    async def _fetch_relay_list_page_with_retries(self, url: RelayUrl, reader: RelayReader, until: int | None) -> tuple[ListPage, int]:
        attempt = 1
        await self._scheduler.wait_for_host_slot(url)
        while True:
            page = await fetch_relay_list_page(reader, until, self._config.list_page_size, self._config.page_timeout_s)
            if page.error is None:
                self._scheduler.record_host_success(url)
                return page, attempt
            if page.event_ids or not is_transient_error(page.error):
                return page, attempt
            self._scheduler.record_host_failure(url, timed_out=page.error == TIMEOUT_REASON)
            retries = self._select_retry_limit(page.error)
            if attempt > retries:
                return page, attempt
            _log.info("%s: page %s, retrying (retry %d/%d)", url, page.error, attempt, retries)
            await self._scheduler.wait_for_host_slot(url)
            if self.is_stopping or self._scheduler.is_host_unreachable(url):
                return page, attempt
            attempt += 1

    def _select_retry_limit(self, error: str) -> int:
        return self._config.max_timeout_retries if error == TIMEOUT_REASON else self._config.max_retries

    def _build_failed_list_fetch(self, event_count: int, attempts: int, error: str) -> ListFetch:
        transient = is_transient_error(error)
        if transient and self.is_stopping:
            return ListFetch(FetchStatus.STOPPED, event_count, attempts, error)
        if event_count:
            return ListFetch(FetchStatus.PARTIAL, event_count, attempts, error)
        status = FetchStatus.GAVE_UP if transient else FetchStatus.REFUSED
        return ListFetch(status, 0, attempts, error)
