from proto.membership_proto import membership_pb2_grpc, membership_pb2
from services.RegistryServiceImpl import RegistryServiceImpl


class MembershipServiceImpl(membership_pb2_grpc.MembershipServiceServicer):
    pass
    # def ListNodes(self, request, context):
    #     print("="*50)
    #     print(f"LIST NODES : {request.request}")
    #     nodes = RegistryServiceImpl().get_node_registry()
    #     for node in nodes:
    #
    #         return membership_pb2.NodeList(node_list=membership_pb2.Node(node_id=))



