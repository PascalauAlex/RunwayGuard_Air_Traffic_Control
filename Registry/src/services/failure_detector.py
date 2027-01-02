import logging
import threading
from time import monotonic

from models.MembershipChange import MembershipEventType
from models.Registry import Registry

logger = logging.getLogger("registry.detector")


def run_failure_detector(registry: Registry, stop_event: threading.Event, interval: float = 0.5,
                         suspect_after: float = 2.0, dead_after: float = 4.0) -> None:
    """Every `interval` seconds: a node without heartbeat for more than `suspect_after`
    becomes SUSPECT, for more than `dead_after` it becomes DEAD (and the epoch grows).

    A timeout cannot tell a slow node from a crashed one; that is why the towers use
    fencing tokens, so a node declared dead by mistake cannot break the runway state.
    """
    while not stop_event.wait(interval):
        try:
            for change in registry.check_failures(monotonic(), suspect_after, dead_after):
                name = "NODE_DEAD" if change.event == MembershipEventType.DEAD else "NODE_SUSPECT"
                logger.warning("%-21s node=%s last_heartbeat=%sms ago epoch=%s",
                               name, change.node_id, change.last_heartbeat_age_ms, change.epoch)
        except Exception:
            logger.exception("failure detector pass failed")
