from datetime import UTC, datetime

from forenzo.core.directory.model import RelayCheck, RelayInfo, RelayRecord, RelayUrl
from forenzo.core.directory.usability import collect_relay_traits
from forenzo.gui.directory.relay_list.constants import CHECKED_AT_FORMAT, FIELD_SEPARATOR, SCHEME_SEPARATOR


def format_relay_label(url: RelayUrl) -> str:
    return url.split(SCHEME_SEPARATOR, 1)[-1]


def format_relay_tooltip(record: RelayRecord) -> str:
    lines = [record.url, _format_relay_origin(record)]
    if record.check is not None:
        lines.extend(_format_relay_check(record.check))
    if record.info is not None:
        lines.extend(_format_relay_info(record.info))
    if traits := collect_relay_traits(record):
        lines.append(FIELD_SEPARATOR.join(sorted(trait.name.lower() for trait in traits)))
    return "\n".join(lines)


def _format_relay_origin(record: RelayRecord) -> str:
    if record.parent is None or record.via is None:
        return f"depth {record.depth}{FIELD_SEPARATOR}seed"
    return f"depth {record.depth}{FIELD_SEPARATOR}{record.via.name.lower()} from {record.parent}"


def _format_relay_check(check: RelayCheck) -> list[str]:
    checked_at = datetime.fromtimestamp(check.checked_at, UTC).astimezone().strftime(CHECKED_AT_FORMAT)
    parts = [check.status.name.lower(), f"{check.event_count} events", f"{check.attempts} attempts", f"checked {checked_at}"]
    return [FIELD_SEPARATOR.join(parts), *([check.reason] if check.reason else [])]


def _format_relay_info(info: RelayInfo) -> list[str]:
    parts = [value for value in (info.name, info.software) if value]
    if info.min_pow_difficulty > 0:
        parts.append(f"pow {info.min_pow_difficulty}")
    lines = [FIELD_SEPARATOR.join(parts)] if parts else []
    if info.supported_nips:
        lines.append("NIPs " + ", ".join(map(str, info.supported_nips)))
    return lines
