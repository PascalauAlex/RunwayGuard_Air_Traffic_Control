from time import monotonic

import time
from grpc_server import GrpcServerFactory
from models.NodeStatusEnum import NodeStatusEnum
from models.Registry import Registry
from models.Node import Node

if __name__ == "__main__":
    # Create a shared registry for all application
    registry = Registry()
    registry.node_registry["node_1"] = Node(node_id="node_1",
                                            address="localhost:8000",
                                            status=NodeStatusEnum.ALIVE,
                                            last_heartbeat=monotonic())
    registry.node_registry["node_2"] = Node(node_id="node_2",
                                            address="localhost:8001",
                                            status=NodeStatusEnum.ALIVE,
                                            last_heartbeat=monotonic())

    # Start registry gRPC server
    # This servicer communicates with Towers via two methods
    # Register -> register a new tower in node_registry, and keeps track of its status
    # HeathBeat -> receives a 1-second hearth beat from the node ( tower ) to know it's still alive
    # grpc_registry_server = GrpcServerFactory(target="[::]:50051",max_workers=10, service="registry", registry = registry)
    # grpc_registry_server.serve()


    # # Start membership gRPC server
    # # This servicer communicates with Gateway via two methods
    # # ListNodes -> sends a list of available nodes for routing one time at startup
    # # WatchMembership -> sends a status of the nodes via a stream
    grpc_membership_sever = GrpcServerFactory(target="[::]:50052", max_workers=10, service="membership", registry= registry)
    grpc_membership_sever.serve()

    time.sleep(2)
    while True:
        try:
            time.sleep(2)
        except KeyboardInterrupt as e:
            print("[Registry service] is shutting down...")
            raise KeyboardInterrupt()




