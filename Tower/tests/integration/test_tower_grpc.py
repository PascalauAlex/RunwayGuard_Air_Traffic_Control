"""TowerService over a real gRPC channel (in-process server on a free port)."""
import grpc
import pytest

from clearance import ClearanceManager
from grpc_server import start_tower_server
from models.tower import Tower
from proto.tower_proto import tower_service_pb2 as pb2
from proto.tower_proto import tower_service_pb2_grpc as pb2_grpc


@pytest.fixture
def tower_stub(clock):
    tower = Tower(node_id="tower-1", address="localhost:0")
    manager = ClearanceManager(tower, clock=clock, lease_seconds=10.0)
    server, port = start_tower_server(manager, 0, max_workers=8)
    channel = grpc.insecure_channel(f"localhost:{port}")
    stub = pb2_grpc.TowerServiceStub(channel)
    stub.AssignAirports(pb2.AssignAirportsRequest(
        epoch=2, node_id="tower-1",
        airports=[pb2.Airport(icao_code="LRCL", runways=[pb2.Runway(name="07/25", surface="concrete")])],
    ), timeout=2)
    yield stub
    channel.close()
    server.stop(grace=None)


def clearance(stub, callsign, runway="07/25", airport="LRCL", kind=pb2.TAKEOFF):
    return stub.RequestClearance(pb2.ClearanceRequest(
        airport=airport, runway=runway, callsign=callsign, type=kind), timeout=2)


def test_assign_airports_applies_newer_and_ignores_older_epoch(tower_stub):
    older = tower_stub.AssignAirports(pb2.AssignAirportsRequest(epoch=1, node_id="tower-1"), timeout=2)
    assert older.applied is False and older.current_epoch == 2


def test_assign_for_another_node_is_rejected(tower_stub):
    with pytest.raises(grpc.RpcError) as err:
        tower_stub.AssignAirports(pb2.AssignAirportsRequest(epoch=3, node_id="tower-2"), timeout=2)
    assert err.value.code() == grpc.StatusCode.FAILED_PRECONDITION


def test_request_clearance_granted_then_denied(tower_stub):
    first = clearance(tower_stub, "ROT123")
    second = clearance(tower_stub, "WZZ456")
    assert first.status == pb2.CLEARANCE_GRANTED
    assert (first.token.epoch, first.token.counter) == (2, 1)
    assert first.node_id == "tower-1"
    assert second.status == pb2.CLEARANCE_DENIED
    assert second.holder == "ROT123" and second.reason == "OCCUPIED"
    assert not second.HasField("token")


def test_not_owner_and_invalid_arguments(tower_stub):
    assert clearance(tower_stub, "ROT1", airport="LRTR", runway="11/29").status == pb2.CLEARANCE_NOT_OWNER
    with pytest.raises(grpc.RpcError) as err:
        clearance(tower_stub, "ROT1", kind=pb2.CLEARANCE_TYPE_UNSPECIFIED)
    assert err.value.code() == grpc.StatusCode.INVALID_ARGUMENT
    with pytest.raises(grpc.RpcError) as err:
        tower_stub.EnterRunway(pb2.RunwayActionRequest(airport="LRCL", runway="07/25", callsign="ROT1"), timeout=2)
    assert err.value.code() == grpc.StatusCode.INVALID_ARGUMENT


def test_zombie_scenario_over_grpc(tower_stub, clock):
    zombie = clearance(tower_stub, "ROT123")
    clock.advance(10.5)                                  # ROT123's lease expires
    winner = clearance(tower_stub, "WZZ456")
    late = tower_stub.EnterRunway(pb2.RunwayActionRequest(
        airport="LRCL", runway="07/25", callsign="ROT123", token=zombie.token), timeout=2)
    assert late.status == pb2.ACTION_STALE_TOKEN
    assert late.current_token == winner.token
    assert late.holder == "WZZ456"


def test_enter_release_and_get_runways(tower_stub):
    granted = clearance(tower_stub, "ROT123")
    request = pb2.RunwayActionRequest(airport="LRCL", runway="07/25", callsign="ROT123", token=granted.token)

    assert tower_stub.EnterRunway(request, timeout=2).status == pb2.ACTION_OK
    state = tower_stub.GetRunways(pb2.GetRunwaysRequest(), timeout=2)
    assert state.node_id == "tower-1" and state.epoch == 2
    assert state.runways[0].status == pb2.RUNWAY_ON_RUNWAY and state.runways[0].holder == "ROT123"

    assert tower_stub.ReleaseRunway(request, timeout=2).status == pb2.ACTION_OK
    state = tower_stub.GetRunways(pb2.GetRunwaysRequest(), timeout=2)
    assert state.runways[0].status == pb2.RUNWAY_FREE
    assert state.runways[0].token == granted.token       # last token kept for stale detection
