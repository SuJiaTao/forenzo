from forenzo.core.network.constants import TIMEOUT_REASON
from forenzo.core.relays.crawler.fetch import is_transient_error
from forenzo.core.relays.crawler.scheduler import HostScheduler
from forenzo.core.relays.model import RelayUrl


def record_host_outcome(scheduler: HostScheduler, url: RelayUrl, error: str | None, *, delivered: bool) -> None:
    if error is None or delivered:
        scheduler.record_host_success(url)
    elif is_transient_error(error):
        scheduler.record_host_failure(url, timed_out=error == TIMEOUT_REASON)
