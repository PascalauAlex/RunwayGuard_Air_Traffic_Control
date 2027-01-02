"""RegistryService + MembershipService over real gRPC (in-process servers on free ports)."""
import threading
from concurrent import futures

import grpc
import pytest

from models.Registry import Registry
from proto.membership_proto import membership_pb2, membership_pb2_grpc
from proto.registry_service_proto import registry_service_pb2, registry_service_pb2_grpc
from services.MembershipServiceImpl import MembershipServiceImpl
from services.RegistryServiceImpl import RegistryServiceImpl


@pytest.fixture
def stubs():
    registry = Registry()
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=8))
    registry_service_pb2_grpc.add_RegistryServiceServicer_to_server(RegistryServiceImpl(registry), server)
    membership_pb2_grpc.add_MembershipServiceServicer_to_server(MembershipServiceImpl(registry, poll_interval=0.05), server)
    port = server.add_insecure_port("localhost:0")
    server.start()
    channel = grpc.insecure_channel(f"localhost:{port}")
    yield registry, registry_service_pb2_grpc.RegistryServiceStub(channel), membership_pb2_grpc.MembershipServiceStub(channel)
    channel.close()
    server.stop(grace=None)


def register(stub, node_id):
    return stub.Register(registry_service_pb2.TowerInfo(node_id=node_id, address=f"{node_id}:1"), timeout=2)


def test_register_returns_growing_epochs_and_list_nodes(stubs):
    _, towers, membership = stubs
    assert register(towers, "tower-1").epoch_number == 1
    assert register(towers, "tower-2").epoch_number == 2
    listed = membership.ListNodes(membership_pb2.NodeRequest(request="test"), timeout=2)
    assert sorted(n.node_id for n in listed.node_list) == ["tower-1", "tower-2"]
    assert listed.epoch == 2


def test_heartbeat_from_unregistered_node_gets_not_found(stubs):
    _, towers, _ = stubs
    with pytest.raises(grpc.RpcError) as err:
        towers.HearthBeat(iter([registry_service_pb2.HearthBeatRequest(node_id="ghost")]), timeout=2)
    assert err.value.code() == grpc.StatusCode.NOT_FOUND


def test_watch_membership_snapshot_then_live_events(stubs):
    registry, towers, membership = stubs
    register(towers, "tower-1")

    stream = membership.WatchMembership(membership_pb2.NodeRequest(request="test"), timeout=5)
    first = next(stream)
    assert first.event == membership_pb2.NODE_ALIVE and first.node.node_id == "tower-1"
    assert next(stream).event == membership_pb2.SNAPSHOT_END

    threading.Timer(0.1, lambda: register(towers, "tower-2")).start()
    joined = next(stream)
    assert joined.event == membership_pb2.NODE_JOINED
    assert joined.node.node_id == "tower-2" and joined.epoch == 2
    stream.cancel()
