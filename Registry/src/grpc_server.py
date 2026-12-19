from typing import Literal
import grpc
from concurrent import futures

from proto.membership_proto import membership_pb2_grpc
from proto.registry_service_proto import registry_service_pb2, registry_service_pb2_grpc
from services.MembershipServiceImpl import MembershipServiceImpl
from services.RegistryServiceImpl import RegistryServiceImpl

AVAILABLE_SERVICES = Literal["registry","membership"]


class GrpcServerFactory:
    def __init__(self, target : str, max_workers : int, service : AVAILABLE_SERVICES):
        self.target = target
        self.max_workers = max_workers
        self.service = service

    def serve(self):
        server = grpc.server(thread_pool=futures.ThreadPoolExecutor(max_workers=self.max_workers))
        server.add_insecure_port
        match self.service:
            case "register":
                self._start_registry_server(server=server)
            case "membership":
                self._start_membership_server(server=server)



    def _start_registry_server(self, server):
        try:
            registry_service_pb2_grpc.add_RegistryServiceServicer_to_server(servicer=RegistryServiceImpl(), server=server)
            server.add_insecure_port(address=self.target)
            server.start()
            print(f"Registry server started on address: {self.target}")
            server.wait_for_termination()
        except grpc.RpcError as e:
            print(e)

    def _start_membership_server(self, server):
        try:
            membership_pb2_grpc.add_MembershipServiceServicer_to_server(servicer=MembershipServiceImpl(), server=server)
            server.add_insecure_port(address=self.target)
            server.start()
            print(f"Membership server started on address : {self.target}")
            server.wait_for_termination()
        except grpc.RpcError as e:
            print(e)




