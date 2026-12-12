import asyncio
import contextlib
import threading
from collections.abc import Awaitable, Callable


class CancelToken:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._soft_requested = threading.Event()
        self._hard_requested = False
        self._soft_callbacks: list[tuple[asyncio.AbstractEventLoop, Callable[[], object]]] = []
        self._loop: asyncio.AbstractEventLoop | None = None
        self._task: asyncio.Task[object] | None = None

    @property
    def is_soft_cancel_requested(self) -> bool:
        return self._soft_requested.is_set()

    def request_soft_cancel(self) -> None:
        with self._lock:
            self._soft_requested.set()
            callbacks, self._soft_callbacks = self._soft_callbacks, []
        for loop, callback in callbacks:
            with contextlib.suppress(RuntimeError):
                loop.call_soon_threadsafe(callback)

    def add_soft_cancel_callback(self, callback: Callable[[], object]) -> None:
        loop = asyncio.get_running_loop()
        with self._lock:
            if not self._soft_requested.is_set():
                self._soft_callbacks.append((loop, callback))
                return
        loop.call_soon(callback)

    def request_hard_cancel(self) -> None:
        self.request_soft_cancel()
        with self._lock:
            self._hard_requested = True
            if self._loop is not None and self._task is not None:
                with contextlib.suppress(RuntimeError):
                    self._loop.call_soon_threadsafe(self._task.cancel)

    def attach_to_current_task(self) -> None:
        task = asyncio.current_task()
        if task is None:
            raise RuntimeError("attach_to_current_task must be called from inside a running task")
        with self._lock:
            self._loop = asyncio.get_running_loop()
            self._task = task
            if self._hard_requested:
                task.cancel()


def run_until_cancelled[T](make_coroutine: Callable[[], Awaitable[T]], token: CancelToken) -> T | None:
    async def run_attached() -> T:
        token.attach_to_current_task()
        return await make_coroutine()

    try:
        return asyncio.run(run_attached())
    except asyncio.CancelledError:
        return None
