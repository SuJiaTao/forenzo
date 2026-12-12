from forenzo.core.directory.model import RejectReason


def classify_relay_rejection(reason: str) -> RejectReason | None:
    lowered = reason.lower()
    return next((rejection for rejection in RejectReason if f"{rejection.value}:" in lowered), None)
