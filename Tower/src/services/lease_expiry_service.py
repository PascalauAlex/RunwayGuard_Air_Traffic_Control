import logging
import threading

from clearance import ClearanceManager

logger = logging.getLogger("tower.lease")


def run_lease_expiry(manager: ClearanceManager, stop_event: threading.Event, interval: float = 0.2) -> None:
    """Frees expired leases every `interval` seconds until shutdown."""
    while not stop_event.wait(interval):
        try:
            manager.expire_leases()
        except Exception:
            # Never let the expiry thread die silently.
            logger.exception("lease expiry pass failed")
