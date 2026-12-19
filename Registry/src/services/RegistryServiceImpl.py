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

    def __init__(self, epoch : int = 1):
        self.registry : Registry  = Registry() # For now in memory registry


    def Register(self, request, context):
        # Check if the node is already in the registry
        if self.registry.check_node(request.node_id):
            node = self.registry.get_node(node_id= request.node_id)
            print(f"Node {node.node_id} is already registered, with status: {node.status}")
            # Check in witch state the node is currently in
            match node.status:
                # In case if the node is already ALIVE do nothing pass
                case NodeStatusEnum.ALIVE:
                    return registry_service_pb2.Epoch(self.registry.epoch)
                case _:
                    print(f"Node {node.node_id} REJOINED")
                    self.registry.modify_node_status(node_id=node.node_id,new_status=NodeStatusEnum.ALIVE)

        # Register the node if is not registered
        new_node = Node(node_id=request.node_id, address=request.address)
        self.registry.node_registry[request.node_id] = new_node
        return registry_service_pb2.Epoch(self.registry.epoch)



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


    def get_node_registry(self) -> dict:
        return self.node_registry









