import grpc.aio
from grpc import aio
from proto.membership_proto import membership_pb2_grpc, membership_pb2
from models.Node import NodeModel

async def get_nodes(target : str = "[::]:50051"):
    node_list = list()
    async with aio.insecure_channel(target=target) as channel:
        try:
            stub = membership_pb2_grpc.MembershipServiceStub(channel=channel)
            nodes = await stub.ListNodes(membership_pb2.NodeRequest(request="get_nodes"))
            for node in nodes:
                new_node = NodeModel(node_id=node.node_id,address=node.address)
                node_list.append(new_node)
            print(f"Discovered nodes : {node_list}")
        except grpc.aio.AioRpcError as e:
            print(e.code(), e.details())
    return node_list







