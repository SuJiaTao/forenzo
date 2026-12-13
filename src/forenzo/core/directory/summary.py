from datetime import UTC, datetime

from forenzo.core.directory.constants import RELAY_NAME_MAX_LENGTH, SEED_ORIGIN_TEXT, SUMMARY_LIST_SEPARATOR, SUMMARY_TIME_FORMAT
from forenzo.core.directory.model import RelayCheck, RelayInfo, RelayRecord, RelaySummary
from forenzo.core.directory.usability import collect_relay_traits
from forenzo.core.shared.text import sanitize_inline_text

type _Rows = tuple[tuple[str, str], ...]


def read_relay_summary(record: RelayRecord) -> RelaySummary:
    info = record.info
    return RelaySummary(
        read_relay_name(record), _read_check_rows(record.check), _read_info_rows(record), _read_nip_rows(info), _read_origin_rows(record)
    )


def read_relay_name(record: RelayRecord) -> str | None:
    info = record.info
    return (sanitize_inline_text(info.name)[:RELAY_NAME_MAX_LENGTH] or None) if info is not None and info.name else None


def _format_local_time(timestamp: int) -> str:
    return datetime.fromtimestamp(timestamp, UTC).astimezone().strftime(SUMMARY_TIME_FORMAT)


def _read_check_rows(check: RelayCheck | None) -> _Rows:
    if check is None:
        return ()
    rows = [
        ("Status", check.status.name.lower()),
        ("Events in sample", str(check.event_count)),
        ("Attempts", str(check.attempts)),
        ("Checked", _format_local_time(check.checked_at)),
    ]
    if check.reason:
        rows.append(("Reason", sanitize_inline_text(check.reason)))
    if check.auth_challenged:
        rows.append(("Auth", "challenged"))
    return tuple(rows)


def _read_info_rows(record: RelayRecord) -> _Rows:
    rows: list[tuple[str, str]] = []
    if (info := record.info) is not None:
        if info.software:
            rows.append(("Software", sanitize_inline_text(info.software)))
        flags = ((info.auth_required, "auth"), (info.payment_required, "payment"), (info.restricted_writes, "restricted writes"))
        if requirements := [label for flag, label in flags if flag]:
            rows.append(("Requires", SUMMARY_LIST_SEPARATOR.join(requirements)))
        if info.min_pow_difficulty > 0:
            rows.append(("PoW", str(info.min_pow_difficulty)))
    if traits := collect_relay_traits(record):
        rows.append(("Traits", SUMMARY_LIST_SEPARATOR.join(sorted(trait.name.lower() for trait in traits))))
    return tuple(rows)


def _read_nip_rows(info: RelayInfo | None) -> _Rows:
    if info is None or not info.supported_nips:
        return ()
    return (("NIPs", SUMMARY_LIST_SEPARATOR.join(map(str, info.supported_nips))),)


def _read_origin_rows(record: RelayRecord) -> _Rows:
    found = SEED_ORIGIN_TEXT if record.parent is None or record.via is None else f"{record.via.name.lower()} from {record.parent}"
    return (("Depth", str(record.depth)), ("Found via", found), ("First seen", _format_local_time(record.first_seen_at)))
