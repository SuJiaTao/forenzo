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
STALE_AFTER_S: Final = 7 * 24 * 3600
BATCH_SIZE: Final = 100
FLUSH_INTERVAL_S: Final = 1.0
REFRESH_SETTINGS_KEY_PREFIX: Final = "refresh."
REFRESH_SETTING_LIMITS: Final = {
    "seed_sample_size": (0, 200),
    "seed_new_relay_goal": (1, 2**14),
    "check_workers": (1, 64),
    "stale_after_s": (3600, 90 * 24 * 3600),
    "check_pages_per_relay": (1, 50),
    "connect_timeout_s": (0.5, 30.0),
    "page_timeout_s": (0.5, 30.0),
    "nip11_timeout_s": (0.5, 30.0),
}
FRONTIER_DEPTH_BIAS: Final = 0.75
