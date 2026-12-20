import threading
from concurrent.futures import thread
from typing import Literal
import grpc
from concurrent import futures
from models.Registry import Registry
from proto.membership_proto import membership_pb2_grpc
from proto.registry_service_proto import registry_service_pb2_grpc
from services.MembershipServiceImpl import MembershipServiceImpl
from services.RegistryServiceImpl import RegistryServiceImpl

AVAILABLE_SERVICES = Literal["registry","membership"]


class GrpcServerFactory:
    def __init__(self, target : str, max_workers : int, service : AVAILABLE_SERVICES, registry : Registry):
        self.target = target
        self.max_workers = max_workers
        self.service = service
        self.registry = registry
        self.server = None

    def serve(self):
        self.server = grpc.server(thread_pool=futures.ThreadPoolExecutor(max_workers=self.max_workers))
        print(f"Server configured...")
        match self.service:
            case "registry":
                print(f"STARTING [REGISTER SERVICE] on address {self.target}")
                print("="*100)
                self._start_registry_server()
            case "membership":
                print(f"STARTING [MEMBERSHIP SERVICE] on address {self.target}")
                print("=" * 100)
                self._start_membership_server(server=self.server)

    def stop(self, grace: float | None) -> threading.Event:
        return self.server.stop(grace)

    def _start_registry_server(self):
        try:
            registry_service_pb2_grpc.add_RegistryServiceServicer_to_server(servicer=RegistryServiceImpl(registry=self.registry), server=self.server)
            self.server.add_insecure_port(address=self.target)
            self.server.start()
            print(f"[REGISTRY SERVICE] started on address: {self.target}")
        except grpc.RpcError as e:
            print(e)



    def _start_membership_server(self):
        try:
            membership_pb2_grpc.add_MembershipServiceServicer_to_server(servicer=MembershipServiceImpl(registry=self.registry), server=server)
            self.server.add_insecure_port(address=self.target)
            self.server.start()
            print(f"[MEMBERSHIP SERVICE] started on address : {self.target}")
        except grpc.RpcError as e:
            print(e)




