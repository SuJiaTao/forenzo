import threading
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

_lease_registry_lock = threading.Lock()
_write_leases: dict[Path, threading.Lock] = {}


class RelayDatabaseBusyError(RuntimeError):
    pass


@contextmanager
def acquire_relay_database_write_lease(path: Path) -> Generator[None]:
    lease = _get_relay_database_write_lease(path)
    if not lease.acquire(blocking=False):
        raise RelayDatabaseBusyError(f"relay store {path} is already being written")
    try:
        yield
    finally:
        lease.release()


def _get_relay_database_write_lease(path: Path) -> threading.Lock:
    with _lease_registry_lock:
        return _write_leases.setdefault(path.resolve(), threading.Lock())
