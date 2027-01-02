from dataclasses import dataclass
from enum import Enum

from models.token import Token



class ClearanceStatus(Enum):
    GRANTED = "granted"
    DENIED = "denied"
    NOT_OWNER = "not_owner"
    UNKNOWN_RUNWAY = "unknown_runway"


@dataclass
class ClearanceResult:
    """Result of RequestClearance. Only GRANTED carries a token and a lease."""
    status: ClearanceStatus
    token: Token | None = None
    holder: str | None = None
    lease_remaining_ms: int | None = None
    reason: str | None = None


class RunwayActionStatus(Enum):
    OK = "ok"
    STALE_TOKEN = "stale_token"
    INVALID_TOKEN = "invalid_token"
    NOT_HOLDER = "not_holder"
    NO_ACTIVE_CLEARANCE = "no_active_clearance"
    NOT_OWNER = "not_owner"
    UNKNOWN_RUNWAY = "unknown_runway"


@dataclass
class RunwayActionResult:
    """Result of EnterRunway / ReleaseRunway."""
    status: RunwayActionStatus
    current_token: Token | None = None
    holder: str | None = None
    lease_remaining_ms: int | None = None