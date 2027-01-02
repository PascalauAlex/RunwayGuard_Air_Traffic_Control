import logging

from models.tower import Tower
from proto.registry_service_proto import registry_service_pb2, registry_service_pb2_grpc

logger = logging.getLogger("tower.registry")


def register_tower(stub: registry_service_pb2_grpc.RegistryServiceStub, tower: Tower,
                   timeout: float = 2.0) -> int:
    """Register this tower in the registry and return the registry's current epoch.

    Raises grpc.RpcError if the registry cannot be reached; the caller retries.
    """
    request = registry_service_pb2.TowerInfo(node_id=tower.node_id, address=tower.address)
    response = stub.Register(request, timeout=timeout)
    return response.epoch_number
