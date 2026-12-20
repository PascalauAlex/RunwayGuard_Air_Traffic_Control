import time

from models.Registry import Registry
from proto.membership_proto import membership_pb2_grpc, membership_pb2



class MembershipServiceImpl(membership_pb2_grpc.MembershipServiceServicer):
    def __init__(self, registry : Registry):
        self.registry = registry

    def ListNodes(self, request, context):
        print("="*100)
        print("[ListNodes] method called")

        alive_nodes = self.registry.get_all_alive_nodes()
        node_list = [
            membership_pb2.Node(node_id=node.node_id, address=node.address)
            for node in alive_nodes
        ]
        print(f"[ListNodes] sending {len(node_list)} nodes")
        return membership_pb2.NodeList(node_list=node_list)


    def WatchMembership(self, request, context):
        print("[WatchMembership] method called")
        while True:
            for node in self.registry.node_registry:
                node = self.registry.node_registry.get(node)
                # Update the node status with a 2-second interval
                time.sleep(2)
                yield membership_pb2.MembershipEvent(node=membership_pb2.Node(node_id=node.node_id,
                                                     address=node.address),
                                                     event=membership_pb2.EventType.NODE_JOINED,
                                                     epoch=self.registry.epoch,
                                                     last_hearth_beat_ms=str(node.last_heartbeat))



