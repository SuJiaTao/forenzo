import logging
from dataclasses import fields, replace
from pathlib import Path

from forenzo.core.relays.service.constants import REFRESH_SETTING_LIMITS, REFRESH_SETTINGS_KEY_PREFIX
from forenzo.core.relays.service.model import RefreshSettings
from forenzo.core.settings.database import open_settings_database

_log = logging.getLogger(__name__)


def load_refresh_settings(path: Path) -> RefreshSettings:
    with open_settings_database(path) as database:
        values = database.load_setting_values()
    defaults = RefreshSettings()
    chosen: dict[str, object] = {}
    for field in fields(RefreshSettings):
        key = REFRESH_SETTINGS_KEY_PREFIX + field.name
        if key not in values:
            continue
        if is_valid_refresh_setting(field.name, values[key], getattr(defaults, field.name)):
            chosen[field.name] = values[key]
        else:
            _log.warning("ignoring invalid setting %s = %r", key, values[key])
    return replace(defaults, **chosen)


def save_refresh_settings(path: Path, settings: RefreshSettings) -> None:
    defaults = RefreshSettings()
    changed: dict[str, object] = {}
    reset: list[str] = []
    for field in fields(RefreshSettings):
        key = REFRESH_SETTINGS_KEY_PREFIX + field.name
        value = getattr(settings, field.name)
        if value == getattr(defaults, field.name):
            reset.append(key)
        else:
            changed[key] = value
    with open_settings_database(path) as database:
        database.write_setting_values(changed, reset)


def is_valid_refresh_setting(name: str, value: object, default: object) -> bool:
    low, high = REFRESH_SETTING_LIMITS[name]
    return isinstance(value, int | float) and type(value) is type(default) and low <= value <= high
