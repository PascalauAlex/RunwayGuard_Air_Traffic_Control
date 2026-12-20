import time

from models.Registry import Registry
from proto.membership_proto import membership_pb2_grpc, membership_pb2



class MembershipServiceImpl(membership_pb2_grpc.MembershipServiceServicer):
    def __init__(self, registry : Registry):
        self.registry = registry

    def ListNodes(self, request, context):
        print("="*100)
        print("[ListNodes] method called")
        node_registry = self.registry.node_registry
        node_list = list()
        alive_nodes = self.registry.get_all_alive_nodes()
        for node in alive_nodes:
            new_node = membership_pb2.Node(node_id=node_registry[node].node_id, address=node_registry[node].address)
            node_list.append(new_node)
        print(f"NODES TO BE SENT: {node_list}")
        return membership_pb2.NodeList(node_list=node_list)


    def WatchMembership(self, request, context):
        print("[WatchMembership] method called")
        while True:
            for node in self.registry.node_registry:
                node = self.registry.node_registry.get(node)
                time.sleep(5)
                yield membership_pb2.MembershipEvent(node=membership_pb2.Node(node_id=node.node_id,
                                                     address=node.address),
                                                     event=membership_pb2.EventType.NODE_JOINED,
                                                     epoch=self.registry.epoch,
                                                     last_hearth_beat_ms=str(node.last_heartbeat))



