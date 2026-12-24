from typing import Final

USER_DATABASE_FILE_NAME: Final = "users.sqlite3"
USER_DATABASE_LABEL: Final = "users"
MAX_STORED_USERS: Final = 2048

MIGRATIONS: Final = {
    1: """
    CREATE TABLE users (
        pubkey TEXT PRIMARY KEY,
        profile_json TEXT NOT NULL,
        profile_created_at INTEGER NOT NULL,
        relay_list_json TEXT,
        dm_relay_list_json TEXT,
        relay_urls TEXT NOT NULL,
        first_seen REAL NOT NULL,
        last_seen REAL NOT NULL,
        sighting_count INTEGER NOT NULL
    );
    """,
}

REPLACE_USER_SQL: Final = "INSERT OR REPLACE INTO users VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)"
EVICT_USERS_SQL: Final = "DELETE FROM users WHERE pubkey NOT IN (SELECT pubkey FROM users ORDER BY last_seen DESC LIMIT ?)"
SELECT_USERS_SQL: Final = "SELECT * FROM (SELECT * FROM users ORDER BY last_seen DESC LIMIT ?) ORDER BY first_seen"
DELETE_USERS_SQL: Final = "DELETE FROM users"
