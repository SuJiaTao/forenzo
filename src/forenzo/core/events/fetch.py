import asyncio
import logging
from collections.abc import Sequence
from concurrent.futures import Future
from functools import partial

import nostr_sdk as ns

from forenzo.core.events.constants import AUTHOR_FETCH_WORKERS
from forenzo.core.events.model import AuthorEventQuery, FetchedEvent, OutboxRequest
from forenzo.core.network.constants import TIMEOUT_REASON
from forenzo.core.network.host import submit_network_work
from forenzo.core.network.relay_reader import RelayReader, open_relay_reader
from forenzo.core.relays.crawler.constants import HOST_UNREACHABLE_REASON
from forenzo.core.relays.crawler.fetch import is_transient_error
from forenzo.core.relays.crawler.scheduler import HostScheduler
from forenzo.core.relays.model import CrawlConfig, RelayUrl
from forenzo.core.shared.cancellation import CancelToken
from forenzo.core.shared.keys import EventIdHex, read_event_id_hex, read_pubkey_hex
from forenzo.core.shared.workers import drain_work_queue

_log = logging.getLogger(__name__)


def start_author_event_fetch(
    plan: Sequence[OutboxRequest], query: AuthorEventQuery, crawl: CrawlConfig, token: CancelToken
) -> Future[tuple[FetchedEvent, ...] | None]:
    return submit_network_work(partial(fetch_author_events, plan, query, crawl, token), token)


async def fetch_author_events(
    plan: Sequence[OutboxRequest], query: AuthorEventQuery, crawl: CrawlConfig, token: CancelToken
) -> tuple[FetchedEvent, ...]:
    run = _AuthorFetchRun(plan, query, crawl, token)
    pending: asyncio.Queue[RelayUrl] = asyncio.Queue()
    for url in run.relay_urls:
        pending.put_nowait(url)
    await drain_work_queue(pending, run.fetch_relay_authors, AUTHOR_FETCH_WORKERS)
    _log.info("author fetch finished: %d relays, %d events", len(run.relay_urls), len(run.fetched_events))
    return run.fetched_events


class _AuthorFetchRun:
    def __init__(self, plan: Sequence[OutboxRequest], query: AuthorEventQuery, crawl: CrawlConfig, token: CancelToken) -> None:
        self._requests: dict[RelayUrl, list[OutboxRequest]] = {}
        for request in plan:
            self._requests.setdefault(request.relay_url, []).append(request)
        self._query = query
        self._crawl = crawl
        self._token = token
        self._stopping = asyncio.Event()
        token.add_soft_cancel_callback(self._stopping.set)
        self._scheduler = HostScheduler(crawl.min_interval_s, crawl.base_backoff_s, crawl.max_backoff_s, crawl.max_host_timeouts, self._stopping)
        self._events: dict[EventIdHex, FetchedEvent] = {}

    @property
    def relay_urls(self) -> tuple[RelayUrl, ...]:
        return tuple(self._requests)

    @property
    def fetched_events(self) -> tuple[FetchedEvent, ...]:
        return tuple(self._events.values())

    async def fetch_relay_authors(self, url: RelayUrl) -> None:
        if self._stopping.is_set() or self._token.is_soft_cancel_requested:
            return
        if self._scheduler.is_host_unreachable(url):
            _log.info("%s: skipped, %s", url, HOST_UNREACHABLE_REASON)
            return
        events: list[ns.Event] = []
        async with open_relay_reader(url) as reader:
            await self._scheduler.wait_for_host_slot(url)
            error = await reader.connect_to_relay(self._crawl.connect_timeout_s)
            if error is None:
                events, error = await self._fetch_author_pages(url, reader)
        if error is None or events:
            self._scheduler.record_host_success(url)
        elif is_transient_error(error):
            self._scheduler.record_host_failure(url, timed_out=error == TIMEOUT_REASON)
        accepted = self._accept_author_events(url, events)
        _log.info("%s: %d events, %d accepted%s", url, len(events), accepted, f", {error}" if error else "")

    async def _fetch_author_pages(self, url: RelayUrl, reader: RelayReader) -> tuple[list[ns.Event], str | None]:
        events: list[ns.Event] = []
        for request in self._requests[url]:
            await self._scheduler.wait_for_host_slot(url)
            page, error = await reader.fetch_event_page(self._build_author_filter(request), self._crawl.page_timeout_s)
            events.extend(page)
            if error is not None:
                return events, error
        return events, None

    def _build_author_filter(self, request: OutboxRequest) -> ns.Filter:
        authors = [ns.PublicKey.parse(author) for author in request.authors]
        query = ns.Filter().kinds([ns.Kind(kind) for kind in self._query.kinds]).authors(authors).limit(len(authors) * self._query.per_author_limit)
        return query if self._query.since is None else query.since(ns.Timestamp.from_secs(self._query.since))

    def _accept_author_events(self, url: RelayUrl, events: list[ns.Event]) -> int:
        authors = {author for request in self._requests[url] for author in request.authors}
        accepted = 0
        for event in events:
            author = read_pubkey_hex(event.author())
            if (
                author in authors
                and event.kind().as_u16() in self._query.kinds
                and (self._query.since is None or event.created_at().as_secs() >= self._query.since)
                and event.verify()
            ):
                event_id = read_event_id_hex(event.id())
                self._events.setdefault(event_id, FetchedEvent(event_id, author, url, event.as_json()))
                accepted += 1
        return accepted
