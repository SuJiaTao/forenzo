from typing import Final

from forenzo.core.directory.model import RelayVerdict
from forenzo.core.directory.refresh.refresh import (
    build_drain_refresh_config,
    build_explore_refresh_config,
    build_health_refresh_config,
    build_seed_refresh_config,
)
from forenzo.gui.directory.model import SettingField

START_BUTTON_TEXT: Final = "Start"
STOP_BUTTON_TEXT: Final = "Stop"
FORCE_STOP_BUTTON_TEXT: Final = "Force stop"
CLEAR_PENDING_BUTTON_TEXT: Final = "Clear pending"
CLEAR_ALL_BUTTON_TEXT: Final = "Clear all…"
QUEUED_BUTTON_FORMAT: Final = "{text} (queued)"
CLEAR_DIALOG_TITLE: Final = "Clear relay directory"
CLEAR_DIALOG_TEXT: Final = "Delete every stored relay? This cannot be undone."
SETTINGS_BUTTON_TEXT: Final = "Settings…"
SETTINGS_DIALOG_TITLE: Final = "Relay settings"
SECONDS_PER_HOUR: Final = 3600
SETTING_DECIMALS: Final = 1
SETTING_FLOAT_STEP: Final = 0.5
SETTINGS_DIALOG_ASPECT_RATIO: Final = 5 / 3
SETTINGS_CARD_MIN_WIDTH: Final = 200
SETTINGS_CARDS: Final = (
    (
        "Growth",
        (
            SettingField("base_relays", "Base relays", "", 1),
            SettingField("max_relays", "Max relays", "", 1),
            SettingField("growth_per_hour", "Growth per hour", "", 1),
            SettingField("depth_bias_percent", "Depth bias", " %", 1),
            SettingField("core_depth", "Core depth", "", 1),
        ),
    ),
    (
        "Health",
        (
            SettingField("core_recheck_s", "Core re-check", " h", SECONDS_PER_HOUR),
            SettingField("other_recheck_s", "Other re-check", " h", SECONDS_PER_HOUR),
            SettingField("unusable_recheck_s", "Unusable re-check", " h", SECONDS_PER_HOUR),
        ),
    ),
    (
        "Seed",
        (
            SettingField("seed_sample_size", "Seed sample size", "", 1),
            SettingField("seed_new_relay_goal", "New-relay goal", "", 1),
        ),
    ),
    (
        "Advanced",
        (
            SettingField("check_workers", "Parallel checks", "", 1),
            SettingField("check_pages_per_relay", "Pages per relay", "", 1),
            SettingField("health_batch_size", "Health batch", "", 1),
            SettingField("drain_batch_size", "Drain batch", "", 1),
            SettingField("explore_new_relay_goal", "Explore goal", "", 1),
            SettingField("connect_timeout_s", "Connect timeout", " s", 1),
            SettingField("page_timeout_s", "Page timeout", " s", 1),
            SettingField("nip11_timeout_s", "NIP-11 timeout", " s", 1),
        ),
    ),
)
FILTER_PLACEHOLDER_TEXT: Final = "Filter"
FILTER_BOX_WIDTH: Final = 300
UPDATE_FLUSH_INTERVAL_MS: Final = 100
AUTO_MODE_TEXT: Final = "Auto"
REFRESH_CONFIG_BUILDERS: Final = {
    "Seed": build_seed_refresh_config,
    "Explore": build_explore_refresh_config,
    "Drain": build_drain_refresh_config,
    "Refresh": build_health_refresh_config,
}
VERDICT_TITLES: Final = {RelayVerdict.PENDING: "Pending", RelayVerdict.AVAILABLE: "Available", RelayVerdict.UNUSABLE: "Unusable"}
OLDEST_FIRST_VERDICTS: Final = frozenset({RelayVerdict.PENDING})
