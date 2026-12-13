from forenzo.core.directory.constants import (
    AUTH_TRAITS,
    DEFAULT_ACCEPTS_PAID_RELAYS,
    DEFAULT_CAN_AUTHENTICATE,
    DEFAULT_MAX_POW_DIFFICULTY,
    KNOWN_INDEXER_URLS,
    STATUS_TRAITS,
    UNUSABLE_TRAITS,
)
from forenzo.core.directory.model import RejectReason, RelayCheck, RelayInfo, RelayRecord, RelayTrait, RelayVerdict, UsabilityRules
from forenzo.core.directory.rejection import classify_relay_rejection


def build_default_usability_rules() -> UsabilityRules:
    return UsabilityRules(
        can_authenticate=DEFAULT_CAN_AUTHENTICATE,
        accepts_paid_relays=DEFAULT_ACCEPTS_PAID_RELAYS,
        max_pow_difficulty=DEFAULT_MAX_POW_DIFFICULTY,
    )


def collect_relay_traits(record: RelayRecord) -> frozenset[RelayTrait]:
    if record.check is None:
        return frozenset()
    known: set[RelayTrait] = {RelayTrait.INDEXER} if record.url in KNOWN_INDEXER_URLS else set()
    return frozenset(_collect_relay_check_traits(record.check) | _collect_relay_info_traits(record.info) | known)


def classify_relay_usability(record: RelayRecord, rules: UsabilityRules) -> RelayVerdict:
    traits = collect_relay_traits(record)
    if record.check is None or RelayTrait.STOPPED in traits:
        return RelayVerdict.PENDING
    blocking = traits & UNUSABLE_TRAITS
    if RelayTrait.AUTH_REQUIRED in traits:
        blocking -= {RelayTrait.REFUSED}
    if blocking:
        return RelayVerdict.UNUSABLE
    if RelayTrait.PAYMENT_REQUIRED in traits and not rules.accepts_paid_relays:
        return RelayVerdict.UNUSABLE
    if traits & AUTH_TRAITS and not rules.can_authenticate:
        return RelayVerdict.UNUSABLE
    if record.info is not None and record.info.min_pow_difficulty > rules.max_pow_difficulty:
        return RelayVerdict.UNUSABLE
    return RelayVerdict.AVAILABLE


def _collect_relay_check_traits(check: RelayCheck) -> set[RelayTrait]:
    rejection = None if check.reason is None else classify_relay_rejection(check.reason)
    present = {
        RelayTrait.AUTH_CHALLENGED: check.auth_challenged,
        RelayTrait.AUTH_REQUIRED: rejection is RejectReason.AUTH_REQUIRED,
    }
    traits = {trait for trait, is_present in present.items() if is_present}
    if check.status in STATUS_TRAITS:
        traits.add(STATUS_TRAITS[check.status])
    return traits


def _collect_relay_info_traits(info: RelayInfo | None) -> set[RelayTrait]:
    if info is None:
        return {RelayTrait.NO_RELAY_INFO}
    present = {
        RelayTrait.AUTH_REQUIRED: info.auth_required,
        RelayTrait.PAYMENT_REQUIRED: info.payment_required,
        RelayTrait.WRITES_RESTRICTED: info.restricted_writes,
        RelayTrait.POW_REQUIRED: info.min_pow_difficulty > 0,
    }
    return {trait for trait, is_present in present.items() if is_present}
