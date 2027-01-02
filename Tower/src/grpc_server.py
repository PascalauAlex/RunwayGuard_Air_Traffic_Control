from concurrent import futures

import grpc

from clearance import ClearanceManager
from proto.tower_proto import tower_service_pb2_grpc
from servicer import TowerServiceImpl


def start_tower_server(manager: ClearanceManager, port: int, max_workers: int = 16) -> tuple[grpc.Server, int]:
    """Start the TowerService gRPC server on all interfaces. Returns (server, bound_port).

    Requests run on a thread pool, so several RequestClearance calls can reach the
    ClearanceManager at the same time; the per-runway locks serialize them.
    """
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="tower-rpc"))
    tower_service_pb2_grpc.add_TowerServiceServicer_to_server(TowerServiceImpl(manager), server)
    bound_port = server.add_insecure_port(f"[::]:{port}")
    server.start()
    return server, bound_port
