from typing import Final

from forenzo.core.relays.model import RelayVerdict
from forenzo.core.relays.service.model import GrowthState, ServiceActivity
from forenzo.gui.relays.model import SettingField

PAUSE_BUTTON_TEXT: Final = "Pause"
RESUME_BUTTON_TEXT: Final = "Resume"
FORCE_STOP_BUTTON_TEXT: Final = "Force stop"
STARTING_STATUS_TEXT: Final = "Starting…"
PAUSING_STATUS_TEXT: Final = "Pausing…"
PAUSED_STATUS_TEXT: Final = "Paused"
SERVICE_STATUS_FORMAT: Final = "{state} · {activity} · {available} available · {pending} pending · {known} known"
GROWTH_STATE_TITLES: Final = {GrowthState.FILL: "Fill", GrowthState.GROW: "Grow", GrowthState.HOLD: "Hold"}
SERVICE_ACTIVITY_TITLES: Final = {
    ServiceActivity.HEALTH: "Health checks",
    ServiceActivity.DRAIN: "Draining",
    ServiceActivity.SEED: "Seeding",
    ServiceActivity.EXPLORE: "Exploring",
    ServiceActivity.IDLE: "Idle",
}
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
VERDICT_TITLES: Final = {RelayVerdict.PENDING: "Pending", RelayVerdict.AVAILABLE: "Available", RelayVerdict.UNUSABLE: "Unusable"}
OLDEST_FIRST_VERDICTS: Final = frozenset({RelayVerdict.PENDING})
RELAY_STRIP_ICON_SIZE: Final = 20
