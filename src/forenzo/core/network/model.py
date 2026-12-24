from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class HttpFetchLimits:
    max_bytes: int
    max_redirects: int
    socket_timeout_s: float
    deadline_s: float
