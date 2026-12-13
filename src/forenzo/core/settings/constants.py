from typing import Final

SETTINGS_FILE_NAME: Final = "settings.sqlite3"
SETTINGS_DATABASE_LABEL: Final = "settings"
MIGRATIONS: Final = {
    1: "CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);",
}
SELECT_SETTINGS_SQL: Final = "SELECT key, value FROM settings"
REPLACE_SETTING_SQL: Final = "INSERT OR REPLACE INTO settings VALUES (?, ?)"
DELETE_SETTING_SQL: Final = "DELETE FROM settings WHERE key = ?"
