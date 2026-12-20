import grpc
from time import monotonic
from models.NodeStatusEnum import NodeStatusEnum
from proto.registry_service_proto import registry_service_pb2_grpc, registry_service_pb2
from models.Registry import Registry
from models.Node import Node

class RegistryServiceImpl(registry_service_pb2_grpc.RegistryServiceServicer):
    """ Implementation of RegistryService,
            available_methods :
                Register:
                     register a new node into node_registry to keep track of all nodes.
                HearthBeat:
                    gets a 1-second hearth beat from the node and sets the apropiate status for nodes
                    witch does not respond in a specified time (2 seconds -> SUSPECT, 5 seconds -> DEAD)
                    (this approach is really restrictive due to sensitive aviatic domain)
    """

    def __init__(self, registry : Registry):
        self.registry = registry

    def Register(self, request, context):
        node = self.registry.get_node(request.node_id)

        # If already registered and alive -> nothing to do
        if node is not None and node.status == NodeStatusEnum.ALIVE:
            print(f"Node {node.node_id} is already registered and ALIVE")
            return registry_service_pb2.Epoch(epoch_number=self.registry.epoch)
        if node is not None:
            print(f"Node {node.node_id} REJOINED (was {node.status})")
        # Register the node if is not registered
        self.registry.add_node(
            Node(node_id=request.node_id,
                 address=request.address,
                 status=NodeStatusEnum.ALIVE,
                 last_heartbeat=monotonic())
        )
        return registry_service_pb2.Epoch(epoch_number=self.registry.epoch)


    def HearthBeat(self, request_iterator, context):
        for hb in request_iterator:
            hb_time = monotonic()
            elapsed = self.registry.record_heartbeat(node_id=hb.node_id, now=monotonic())

            if elapsed is None:
                # abort() raises, so the loop stops here
                context.abort(grpc.StatusCode.NOT_FOUND, f"Node {hb.node_id} is not registered")

            if elapsed > 2.0:
                print(f"Node {hb.node_id} is suspect elapsed time from last heart beat {elapsed}")
                self.registry.modify_node_status(node_id=hb.node_id,
                                                 new_status=NodeStatusEnum.SUSPECT)

        return registry_service_pb2.HearthBeatResponse(akn="akn")




    









