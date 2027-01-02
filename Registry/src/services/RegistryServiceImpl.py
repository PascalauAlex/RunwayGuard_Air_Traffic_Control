import logging
from time import monotonic

import grpc

from models.Registry import Registry
from proto.registry_service_proto import registry_service_pb2, registry_service_pb2_grpc

logger = logging.getLogger("registry.towers")


class RegistryServiceImpl(registry_service_pb2_grpc.RegistryServiceServicer):
    """ Implementation of RegistryService (server: Registry, client: Tower).
            Register:
                registers a tower (or registers it again) and returns the new epoch.
            HearthBeat:
                client stream, one message per second from every tower. Only records the
                time; the failure detector thread decides SUSPECT / DEAD from the ages.
                A node the registry does not know (or already declared DEAD) gets NOT_FOUND
                and must register again.
    """

    def __init__(self, registry: Registry):
        self.registry = registry

    def Register(self, request, context):
        if not request.node_id or not request.address:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "node_id and address are required")
        epoch = self.registry.register_node(request.node_id, request.address, monotonic())
        logger.info("NODE_JOINED           node=%s address=%s epoch=%s", request.node_id, request.address, epoch)
        return registry_service_pb2.Epoch(epoch_number=epoch)

    def HearthBeat(self, request_iterator, context):
        for hb in request_iterator:
            if not self.registry.heartbeat(hb.node_id, monotonic()):
                logger.warning("HEARTBEAT_REJECTED    node=%s (unknown or DEAD, must register again)", hb.node_id)
                # abort() raises, so the stream ends here
                context.abort(grpc.StatusCode.NOT_FOUND, f"Node {hb.node_id} is not registered")
        return registry_service_pb2.HearthBeatResponse(akn="akn")
