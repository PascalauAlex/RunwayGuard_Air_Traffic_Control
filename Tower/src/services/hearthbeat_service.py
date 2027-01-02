import logging
import threading

import grpc

from models.tower import Tower
from proto.registry_service_proto import registry_service_pb2, registry_service_pb2_grpc
from services.register_service import register_tower

logger = logging.getLogger("tower.registry")


def heartbeat_generator(tower: Tower, stop_event: threading.Event, interval: float):
    """Yields one heartbeat every `interval` seconds until shutdown."""
    while not stop_event.is_set():
        yield registry_service_pb2.HearthBeatRequest(
            node_id=tower.node_id,
            address=tower.address,
            status=registry_service_pb2.Status.ALIVE,
        )
        stop_event.wait(interval)


def run_registry_connection(tower: Tower, registry_address: str, stop_event: threading.Event,
                            heartbeat_interval: float = 1.0, retry_delay: float = 1.0,
                            max_retry_delay: float = 2.0) -> None:
    """Register, then keep the heartbeat stream open for as long as the tower runs.

    Any failure (registry down, stream broken, node unknown to the registry because it was
    declared DEAD or the registry restarted) leads to: wait, then Register again and reopen
    the stream. Register and heartbeat always use the same registry address.
    """
    delay = retry_delay
    while not stop_event.is_set():
        try:
            with grpc.insecure_channel(registry_address) as channel:
                stub = registry_service_pb2_grpc.RegistryServiceStub(channel)
                registry_epoch = register_tower(stub, tower)
                logger.info("REGISTERED            node=%s address=%s registry=%s registry_epoch=%s",
                            tower.node_id, tower.address, registry_address, registry_epoch)
                delay = retry_delay
                # Blocks while the stream is open; returns only when the generator ends (shutdown).
                stub.HearthBeat(heartbeat_generator(tower, stop_event, heartbeat_interval))
        except grpc.RpcError as err:
            if stop_event.is_set():
                break
            if err.code() == grpc.StatusCode.NOT_FOUND:
                logger.warning("HEARTBEAT_REJECTED    node=%s registry does not know this node -> register again",
                               tower.node_id)
                delay = retry_delay
            else:
                logger.warning("REGISTRY_UNREACHABLE  node=%s code=%s retry_in=%.1fs",
                               tower.node_id, err.code().name, delay)
        if stop_event.wait(delay):
            break
        delay = min(delay * 2, max_retry_delay)
    logger.info("HEARTBEAT_STOPPED     node=%s", tower.node_id)
