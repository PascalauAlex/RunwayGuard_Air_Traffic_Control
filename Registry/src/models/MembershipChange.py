from dataclasses import dataclass
from enum import Enum


class MembershipEventType(Enum):
    JOINED = "joined"            # registered (or registered again): epoch + 1
    SUSPECT = "suspect"          # no heartbeat for more than SUSPECT_AFTER
    RECOVERED = "recovered"      # heartbeat again while SUSPECT
    DEAD = "dead"                # no heartbeat for more than DEAD_AFTER: epoch + 1
    ALIVE = "alive"              # snapshot only
    SNAPSHOT_END = "snapshot_end"  # snapshot only


@dataclass(frozen=True)
class MembershipChange:
    """One membership event, independent of gRPC (the servicer converts it)."""
    event: MembershipEventType
    node_id: str
    address: str
    epoch: int
    last_heartbeat_age_ms: int = 0
