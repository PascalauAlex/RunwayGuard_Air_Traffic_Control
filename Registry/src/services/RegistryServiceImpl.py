from time import monotonic
from models.NodeStatusEnum import NodeStatusEnum
from proto.registry_service_proto import registry_service_pb2_grpc, registry_service_pb2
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

    def __init__(self, epoch : int = 1):
        self.node_registry : dict[str, NodeStatusEnum] = dict() # For now in memory registry
        self.epoch = epoch

    def Register(self, request, context):
        # Check if the node is already in the registry
        if self.node_registry.get(request.node_id):
            print(f"Node {request.node_id} is already registered, with status: {self.node_registry[request.node_id]}")
            # Check in witch state the node is currently in
            match self.node_registry[request.node_id]:
                # In case if the node is already ALIVE do nothing pass
                case NodeStatusEnum.ALIVE:
                    return registry_service_pb2.Epoch(self.epoch)
                case _:
                    print(f"Node {request.node_id} is now ALIVE again.")
                    self.node_registry[request.node_id] = NodeStatusEnum.ALIVE
        # Register the node if is not registered
        self.node_registry[request.node_id] = NodeStatusEnum.ALIVE
        return registry_service_pb2.Epoch(self.epoch)

    def HearthBeat(self, request_iterator, context):
        start = monotonic()
        for hb in request_iterator:
            hb_time = monotonic()
            if hb_time - start > 2:
                print(f"Node {hb.node_id} is suspect elapsed time from last heart beat {hb_time - start}")
                # If elapsed time from the last hb is more than 2 seconds register it as SUSPECT
                self.node_registry[hb.node_id] = NodeStatusEnum.SUSPECT
            if hb_time - start > 5:
                # TODO : When a node is declared DEAD, inform the gateway, and provide a new NodeList with ALIVE and SUSPECT ones
                print(f"Node {hb.node_id} is assumed dead")
                self.node_registry[hb.node_id] = NodeStatusEnum.DEAD
        return registry_service_pb2.HearthBeatResponse(akn="akn")









