from queue import PriorityQueue
from tarfile import REGULAR_TYPES

import grpc.aio
from grpc import aio
from proto.membership_proto import membership_pb2_grpc, membership_pb2


async def get_nodes(target : str = "localhost:50052"):
    """ At startup get all nodes that are kept in registry and available """
    node_list = list()
    async with aio.insecure_channel(target=target) as channel:
        try:
            stub = membership_pb2_grpc.MembershipServiceStub(channel=channel)
            response = await stub.ListNodes(membership_pb2.NodeRequest(request="GATEWAY_API"))
            for node in response.node_list:
                node_list.append(node)
        except grpc.aio.AioRpcError as e:
            print("GET NODES ERROR")
            print(e)
    return node_list


async def watch_membership(target : str = "localhost:50052"):
    """ Continuous stream from server providing events regarding Nodes """
    async with aio.insecure_channel(target=target) as channel:
        try:
            stub = membership_pb2_grpc.MembershipServiceStub(channel=channel)
            response = stub.WatchMembership(membership_pb2.NodeRequest(request="GATEWAY_API"))
            async for r in response:
                print("="*50)
                print(f"[Node] : {r.node.node_id}|{r.node.address}\n[EventType] : {r.event}\n[Epoch] : {r.epoch}\n[LastHearthBeat] : {r.last_hearth_beat_ms}")

        except grpc.aio.AioRpcError as e:
            print("WATCH MEMBERSHIP ERROR")
            print(e.code(), e.details())








