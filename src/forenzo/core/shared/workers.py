import asyncio
import logging
from collections.abc import Awaitable, Callable

from forenzo.core.shared.constants import WORK_QUEUE_FAILED_MESSAGE

_log = logging.getLogger(__name__)


async def drain_work_queue[T](queue: asyncio.Queue[T], handle_item: Callable[[T], Awaitable[None]], worker_count: int) -> None:
    workers = {asyncio.create_task(_run_queue_worker(queue, handle_item)) for _ in range(worker_count)}
    joined = asyncio.create_task(queue.join())
    errors: list[BaseException] = []
    try:
        while not joined.done():
            done, _ = await asyncio.wait([joined, *workers], return_when=asyncio.FIRST_COMPLETED)
            for worker in done & workers:
                workers.discard(worker)
                if (error := worker.exception()) is not None:
                    _log.warning("work item failed: %r", error)
                    errors.append(error)
                workers.add(asyncio.create_task(_run_queue_worker(queue, handle_item)))
    finally:
        for task in (*workers, joined):
            task.cancel()
        await asyncio.gather(*workers, joined, return_exceptions=True)
    if errors:
        raise BaseExceptionGroup(WORK_QUEUE_FAILED_MESSAGE, errors)


async def _run_queue_worker[T](queue: asyncio.Queue[T], handle_item: Callable[[T], Awaitable[None]]) -> None:
    while True:
        item = await queue.get()
        try:
            await handle_item(item)
        finally:
            queue.task_done()
