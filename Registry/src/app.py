import time

from grpc_server import GrpcServerFactory
from models.Registry import Registry

if __name__ == "__main__":
    # Create a shared registry for all application
    registry = Registry()

    # Start registry gRPC server
    # This servicer communicates with Towers via two methods
    # Register -> register a new tower in node_registry, and keeps track of its status
    # HeathBeat -> receives a 1-second hearth beat from the node ( tower ) to know it's still alive
    grpc_registry_server = GrpcServerFactory(target="localhost:8000",max_workers=10, service="registry", registry = registry)
    grpc_registry_server.serve()

    time.sleep(2)

    # Start membership gRPC server
    # This servicer communicates with Gateway via two methods
    # ListNodes -> sends a list of available nodes for routing one time at startup
    # WatchMembership -> sends a status of the nodes via a stream
    grpc_membership_sever = GrpcServerFactory(target="localhost:80001", max_workers=10, service="membership", registry= registry)
    grpc_membership_sever.serve()



