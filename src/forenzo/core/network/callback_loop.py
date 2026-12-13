import asyncio
import threading
from functools import cache
from typing import cast

import nostr_sdk as ns

from forenzo.core.network.constants import CALLBACK_THREAD_NAME


@cache
def ensure_callback_loop() -> asyncio.AbstractEventLoop:
    # NOTE: nostr-sdk calls async Python callbacks (AdmitPolicy) from its own threads, which have no running loop;
    # uniffi_set_event_loop routes them to this dedicated loop. Replace with the network thread's loop once it exists.
    loop = asyncio.new_event_loop()
    threading.Thread(target=loop.run_forever, name=CALLBACK_THREAD_NAME, daemon=True).start()
    # NOTE: the binding annotates BaseEventLoop; new_event_loop() is typed AbstractEventLoop but is a BaseEventLoop at runtime.
    ns.uniffi_set_event_loop(cast("asyncio.BaseEventLoop", loop))
    return loop
