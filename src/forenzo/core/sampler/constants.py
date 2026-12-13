from typing import Final

from forenzo.core.directory.model import ListKind

SAMPLE_KINDS: Final = (1,)
NOTE_KIND: Final = 1
PROFILE_KIND: Final = 0
SAMPLE_WINDOW_S: Final = 12 * 3600
EVENTS_PER_RELAY: Final = 10
NOTES_PER_RELAY: Final = 20
SAMPLE_TARGET: Final = 50
MAX_SAMPLED_RELAYS: Final = 25
SAMPLE_WORKERS: Final = 5
FOLLOWUP_KINDS: Final = (PROFILE_KIND, ListKind.RELAY_LIST, ListKind.DM_RELAY_LIST)
FOLLOWUP_AUTHOR_CHUNK: Final = 100
MAX_FOLLOWUP_RELAYS: Final = 2
