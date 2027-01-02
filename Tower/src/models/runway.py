import threading
from dataclasses import dataclass, field

from models.clearancetype import ClearanceType
from models.runwaystatus import RunwayStatus
from models.token import Token


@dataclass
class Runway:
    """A physical runway, identified by both ends, e.g. "07/25".

    `token` keeps the last issued token even after the runway becomes FREE,
    so a late client (zombie) with an older token is reported as STALE_TOKEN.
    `expires_at` is measured on the monotonic clock, never on wall-clock time.
    """
    name: str
    status: RunwayStatus = RunwayStatus.FREE
    holder: str | None = None
    clearance_type: ClearanceType | None = None
    token: Token | None = None
    counter: int = 0
    expires_at: float | None = None
    lock: threading.Lock = field(default_factory=threading.Lock, repr=False, compare=False)

    def is_active(self, now: float) -> bool:
        """A lease is active only while its deadline is in the future, whatever `status` says."""
        return (
            self.status != RunwayStatus.FREE
            and self.expires_at is not None
            and self.expires_at > now
        )

    def lease_remaining_ms(self, now: float) -> int:
        if self.expires_at is None:
            return 0
        return max(0, int((self.expires_at - now) * 1000))

    def set_free(self) -> None:
        """Back to FREE. The last token is kept for stale-token detection."""
        self.status = RunwayStatus.FREE
        self.holder = None
        self.clearance_type = None
        self.expires_at = None