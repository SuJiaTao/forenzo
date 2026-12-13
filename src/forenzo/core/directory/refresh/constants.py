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
