import logging
import os
import signal
import threading

from clearance import ClearanceManager
from models.tower import Tower
from services.hearthbeat_service import run_registry_connection
from services.lease_expiry_service import run_lease_expiry

logger = logging.getLogger("tower")


def load_config() -> dict:
    """Same code for all 3 towers; only the environment differs.

    Example (PowerShell):  $env:NODE_ID="tower-2"; $env:ADVERTISED_ADDRESS="localhost:50062"; uv run src/app.py
    Example (bash):        NODE_ID=tower-2 ADVERTISED_ADDRESS=localhost:50062 uv run src/app.py
    """
    return {
        "node_id": os.getenv("NODE_ID", "tower-1"),
        # Address other components use to call this tower (not [::]).
        "advertised_address": os.getenv("ADVERTISED_ADDRESS", "localhost:50061"),
        "registry_address": os.getenv("REGISTRY_ADDRESS", "localhost:50051"),
        "lease_seconds": float(os.getenv("LEASE_SECONDS", "10")),
        "heartbeat_interval": float(os.getenv("HEARTBEAT_INTERVAL", "1.0")),
        "expiry_check_interval": float(os.getenv("EXPIRY_CHECK_INTERVAL", "0.2")),
    }


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s.%(msecs)03d %(message)s", datefmt="%H:%M:%S")
    config = load_config()

    tower = Tower(node_id=config["node_id"], address=config["advertised_address"])
    manager = ClearanceManager(tower, lease_seconds=config["lease_seconds"])
    stop_event = threading.Event()

    threads = [
        threading.Thread(
            target=run_registry_connection,
            args=(tower, config["registry_address"], stop_event, config["heartbeat_interval"]),
            name="registry-connection",
            daemon=True,
        ),
        threading.Thread(
            target=run_lease_expiry,
            args=(manager, stop_event, config["expiry_check_interval"]),
            name="lease-expiry",
            daemon=True,
        ),
    ]
    for thread in threads:
        thread.start()

    # TODO (next step): start the TowerService gRPC server on the port of ADVERTISED_ADDRESS.
    # Its servicer receives `manager` and only converts _pb2 messages <-> models.

    try:
        signal.signal(signal.SIGTERM, lambda *_: stop_event.set())  # docker stop
    except (ValueError, OSError):
        pass

    logger.info("TOWER_STARTED         node=%s address=%s", tower.node_id, tower.address)
    try:
        while not stop_event.wait(0.5):
            pass
    except KeyboardInterrupt:
        pass
    finally:
        logger.info("TOWER_STOPPING        node=%s", tower.node_id)
        stop_event.set()
        for thread in threads:
            thread.join(timeout=3)


if __name__ == "__main__":
    main()