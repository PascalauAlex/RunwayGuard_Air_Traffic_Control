import logging

import grpc

from clearance import ClearanceManager
from models.airport import Airport
from models.clearancetype import ClearanceType
from models.results import ClearanceResult, ClearanceStatus, RunwayActionResult, RunwayActionStatus
from models.runway import Runway
from models.token import Token
from proto.tower_proto import tower_service_pb2 as pb2
from proto.tower_proto import tower_service_pb2_grpc as pb2_grpc

logger = logging.getLogger("tower.grpc")

# ---------------------------------------------------------------- enum mappings (_pb2 <-> models)

_CLEARANCE_TYPE_FROM_PB = {
    pb2.TAKEOFF: ClearanceType.TAKEOFF,
    pb2.LANDING: ClearanceType.LANDING,
}

_CLEARANCE_STATUS_TO_PB = {
    ClearanceStatus.GRANTED: pb2.CLEARANCE_GRANTED,
    ClearanceStatus.DENIED: pb2.CLEARANCE_DENIED,
    ClearanceStatus.NOT_OWNER: pb2.CLEARANCE_NOT_OWNER,
    ClearanceStatus.UNKNOWN_RUNWAY: pb2.CLEARANCE_UNKNOWN_RUNWAY,
}

_ACTION_STATUS_TO_PB = {
    RunwayActionStatus.OK: pb2.ACTION_OK,
    RunwayActionStatus.STALE_TOKEN: pb2.ACTION_STALE_TOKEN,
    RunwayActionStatus.INVALID_TOKEN: pb2.ACTION_INVALID_TOKEN,
    RunwayActionStatus.NOT_HOLDER: pb2.ACTION_NOT_HOLDER,
    RunwayActionStatus.NO_ACTIVE_CLEARANCE: pb2.ACTION_NO_ACTIVE_CLEARANCE,
    RunwayActionStatus.NOT_OWNER: pb2.ACTION_NOT_OWNER,
    RunwayActionStatus.UNKNOWN_RUNWAY: pb2.ACTION_UNKNOWN_RUNWAY,
}

_RUNWAY_STATUS_TO_PB = {
    "FREE": pb2.RUNWAY_FREE,
    "CLEARED": pb2.RUNWAY_CLEARED,
    "ON_RUNWAY": pb2.RUNWAY_ON_RUNWAY,
}


def _token_to_pb(token: Token | None) -> pb2.Token | None:
    return pb2.Token(epoch=token.epoch, counter=token.counter) if token is not None else None


def _airport_from_pb(airport: pb2.Airport) -> Airport:
    coordinates = None
    if airport.HasField("coordinates"):
        coordinates = (airport.coordinates.latitude, airport.coordinates.longitude)
    return Airport(
        icao_code=airport.icao_code,
        iata_code=airport.iata_code,
        name=airport.name,
        coordinates=coordinates,
        runways={runway.name: Runway(name=runway.name) for runway in airport.runways},
    )


class TowerServiceImpl(pb2_grpc.TowerServiceServicer):
    """gRPC boundary of the tower: validates requests, converts _pb2 <-> models,
    and delegates every decision to ClearanceManager. No clearance logic lives here."""

    def __init__(self, manager: ClearanceManager):
        self.manager = manager
        self.tower = manager.tower

    # ------------------------------------------------------------ AssignAirports

    def AssignAirports(self, request, context):
        if request.node_id and request.node_id != self.tower.node_id:
            context.abort(grpc.StatusCode.FAILED_PRECONDITION,
                          f"assignment for {request.node_id} sent to {self.tower.node_id}")
        for airport in request.airports:
            if not airport.icao_code:
                context.abort(grpc.StatusCode.INVALID_ARGUMENT, "airport without icao_code")

        airports = [_airport_from_pb(airport) for airport in request.airports]
        applied = self.manager.assign_airports(request.epoch, airports)
        return pb2.AssignAirportsResponse(applied=applied, current_epoch=self.tower.epoch)

    # ------------------------------------------------------------ RequestClearance

    def RequestClearance(self, request, context):
        self._require(context, airport=request.airport, runway=request.runway, callsign=request.callsign)
        clearance_type = _CLEARANCE_TYPE_FROM_PB.get(request.type)
        if clearance_type is None:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "type must be TAKEOFF or LANDING")

        result: ClearanceResult = self.manager.request_clearance(
            request.airport, request.runway, request.callsign, clearance_type)
        return pb2.ClearanceResponse(
            status=_CLEARANCE_STATUS_TO_PB[result.status],
            token=_token_to_pb(result.token),
            holder=result.holder or "",
            lease_remaining_ms=result.lease_remaining_ms or 0,
            reason=result.reason or "",
            node_id=self.tower.node_id,
            epoch=self.tower.epoch,
        )

    # ------------------------------------------------------------ EnterRunway / ReleaseRunway

    def EnterRunway(self, request, context):
        token = self._validate_action(request, context)
        return self._action_response(self.manager.enter_runway(
            request.airport, request.runway, request.callsign, token))

    def ReleaseRunway(self, request, context):
        token = self._validate_action(request, context)
        return self._action_response(self.manager.release_runway(
            request.airport, request.runway, request.callsign, token))

    # ------------------------------------------------------------ GetRunways

    def GetRunways(self, request, context):
        states = []
        for state in self.manager.runway_states():
            states.append(pb2.RunwayState(
                airport=state["airport"],
                runway=state["runway"],
                status=_RUNWAY_STATUS_TO_PB[state["status"]],
                holder=state["holder"] or "",
                token=_token_to_pb(state["token"]),
                lease_remaining_ms=state["lease_remaining_ms"],
            ))
        return pb2.GetRunwaysResponse(node_id=self.tower.node_id, epoch=self.tower.epoch, runways=states)

    # ------------------------------------------------------------ helpers

    @staticmethod
    def _require(context, **fields: str) -> None:
        missing = [name for name, value in fields.items() if not value]
        if missing:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, f"missing fields: {', '.join(missing)}")

    def _validate_action(self, request, context) -> Token:
        self._require(context, airport=request.airport, runway=request.runway, callsign=request.callsign)
        if not request.HasField("token"):
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "missing field: token")
        return Token(epoch=request.token.epoch, counter=request.token.counter)

    def _action_response(self, result: RunwayActionResult) -> pb2.RunwayActionResponse:
        return pb2.RunwayActionResponse(
            status=_ACTION_STATUS_TO_PB[result.status],
            current_token=_token_to_pb(result.current_token),
            holder=result.holder or "",
            lease_remaining_ms=result.lease_remaining_ms or 0,
            node_id=self.tower.node_id,
            epoch=self.tower.epoch,
        )
