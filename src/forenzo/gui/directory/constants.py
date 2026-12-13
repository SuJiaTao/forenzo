from typing import Final

from forenzo.core.directory.model import RelayVerdict
from forenzo.core.directory.refresh.refresh import build_drain_refresh_config, build_seed_refresh_config, build_stale_refresh_config

START_BUTTON_TEXT: Final = "Start"
STOP_BUTTON_TEXT: Final = "Stop"
FORCE_STOP_BUTTON_TEXT: Final = "Force stop"
CLEAR_BUTTON_TEXT: Final = "Clear"
CLEAR_DIALOG_TITLE: Final = "Clear relay directory"
CLEAR_DIALOG_TEXT: Final = "Delete every stored relay? This cannot be undone."
FILTER_PLACEHOLDER_TEXT: Final = "Filter"
FILTER_BOX_WIDTH: Final = 300
UPDATE_FLUSH_INTERVAL_MS: Final = 100
REFRESH_CONFIG_BUILDERS: Final = {"Seed": build_seed_refresh_config, "Drain": build_drain_refresh_config, "Refresh": build_stale_refresh_config}
VERDICT_TITLES: Final = {RelayVerdict.PENDING: "Pending", RelayVerdict.AVAILABLE: "Available", RelayVerdict.UNUSABLE: "Unusable"}
OLDEST_FIRST_VERDICTS: Final = frozenset({RelayVerdict.PENDING})
RELAY_CARD_OBJECT_NAME: Final = "relayCard"
RELAY_CARD_STYLE: Final = "QFrame#{name} {{ border: {width}px solid {border}; border-radius: {radius}px; }}"
RELAY_CARD_ICON_SIZE: Final = 48
