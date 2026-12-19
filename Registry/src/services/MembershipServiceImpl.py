from models.Registry import Registry
from proto.membership_proto import membership_pb2_grpc, membership_pb2



class MembershipServiceImpl(membership_pb2_grpc.MembershipServiceServicer):
    def __init__(self, registry : Registry):
        self.registry = registry

    def ListNodes(self, request, context):
        print("="*50)
        print(f"LIST NODES : {request.request}")
        node_registry = self.registry.node_registry
        node_list = list()
        for node in node_registry:
            new_node = membership_pb2.Node(node_id=node_registry[node].node_id, address=node_registry[node].address)
            node_list.append(new_node)
        print(f"Nodes to be sent to GATEWAY : {node_list}")
        return membership_pb2.NodeList(node_list)




