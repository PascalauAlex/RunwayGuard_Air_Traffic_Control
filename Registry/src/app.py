import logging
import os
import signal
import threading

from grpc_server import GrpcServerFactory
from models.Registry import Registry
from services.failure_detector import run_failure_detector


def load_config() -> dict:
    return {
        "registry_port": int(os.getenv("REGISTRY_PORT", "50051")),
        "membership_port": int(os.getenv("MEMBERSHIP_PORT", "50052")),
        "check_interval": float(os.getenv("FAILURE_CHECK_INTERVAL", "0.5")),
        "suspect_after": float(os.getenv("SUSPECT_AFTER", "2.0")),
        "dead_after": float(os.getenv("DEAD_AFTER", "4.0")),
    }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s.%(msecs)03d %(message)s", datefmt="%H:%M:%S")
    config = load_config()

    # Shared registry for the whole application (both gRPC services and the failure detector)
    registry = Registry()

    # RegistryService, used by the Towers:
    #   Register   -> registers a tower (new epoch) and keeps track of it
    #   HearthBeat -> client stream, one heartbeat per second from every tower
    grpc_registry_server = GrpcServerFactory(target=f"[::]:{config['registry_port']}", max_workers=10,
                                             service="registry", registry=registry)

    # MembershipService, used by the Gateway:
    #   ListNodes       -> current members and epoch
    #   WatchMembership -> snapshot of the members, then every change (stream)
    grpc_membership_server = GrpcServerFactory(target=f"[::]:{config['membership_port']}", max_workers=10,
                                               service="membership", registry=registry)

    shutdown_event = threading.Event()

    def handle_shutdown(signum, frame):
        print(f"[MAIN] received signal {signum}, shutting down...")
        shutdown_event.set()

    signal.signal(signal.SIGINT, handle_shutdown)   # Ctrl+C
    signal.signal(signal.SIGTERM, handle_shutdown)  # docker stop / kill

    grpc_registry_server.serve()
    grpc_membership_server.serve()

    # Failure detector: ALIVE -> SUSPECT (> 2 s without heartbeat) -> DEAD (> 4 s)
    detector = threading.Thread(
        target=run_failure_detector,
        args=(registry, shutdown_event, config["check_interval"], config["suspect_after"], config["dead_after"]),
        name="failure-detector",
        daemon=True,
    )
    detector.start()

    shutdown_event.wait()

    registry_done = grpc_registry_server.stop(grace=2.0)
    membership_done = grpc_membership_server.stop(grace=2.0)
    registry_done.wait()
    membership_done.wait()
    detector.join(timeout=2)
    print("[MAIN] all servers stopped")
