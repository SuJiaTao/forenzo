from typing import Final

BOOTSTRAP_SEEDS: Final = (
    "wss://relay.damus.io",
    "wss://nos.lol",
    "wss://relay.primal.net",
    "wss://relay.snort.social",
    "wss://nostr.mom",
    "wss://relay.ditto.pub",
    "wss://purplepag.es",
    "wss://indexer.coracle.social",
    "wss://user.kindpag.es",
    "wss://relay.nos.social",
    "wss://directory.yabu.me",
)
SEED_SAMPLE_SIZE: Final = 20
SEED_NEW_RELAY_GOAL: Final = 1024
CHECK_PAGES_PER_RELAY: Final = 1
CHECK_WORKERS: Final = 32
BASE_RELAYS: Final = 1024
MAX_RELAYS: Final = 2**13
GROWTH_PER_HOUR: Final = 16
DEPTH_BIAS_PERCENT: Final = 75
CORE_DEPTH: Final = 1
CORE_RECHECK_S: Final = 6 * 3600
OTHER_RECHECK_S: Final = 24 * 3600
UNUSABLE_RECHECK_S: Final = 7 * 24 * 3600
HEALTH_BATCH_SIZE: Final = 64
DRAIN_BATCH_SIZE: Final = 256
EXPLORE_NEW_RELAY_GOAL: Final = 128
PERCENT: Final = 100
GROWTH_WINDOW_S: Final = 3600.0
SERVICE_IDLE_S: Final = 60.0
BATCH_SIZE: Final = 100
FLUSH_INTERVAL_S: Final = 1.0
REFRESH_SETTINGS_KEY_PREFIX: Final = "refresh."
REFRESH_SETTING_LIMITS: Final = {
    "seed_sample_size": (0, 200),
    "seed_new_relay_goal": (1, 2**14),
    "check_workers": (1, 64),
    "check_pages_per_relay": (1, 50),
    "connect_timeout_s": (0.5, 30.0),
    "page_timeout_s": (0.5, 30.0),
    "nip11_timeout_s": (0.5, 30.0),
    "base_relays": (1, 2**14),
    "max_relays": (1, 2**15),
    "growth_per_hour": (0, 1024),
    "depth_bias_percent": (0, 100),
    "core_depth": (0, 16),
    "core_recheck_s": (3600, 90 * 24 * 3600),
    "other_recheck_s": (3600, 90 * 24 * 3600),
    "unusable_recheck_s": (3600, 90 * 24 * 3600),
    "health_batch_size": (1, 1024),
    "drain_batch_size": (1, 4096),
    "explore_new_relay_goal": (1, 2**14),
}
