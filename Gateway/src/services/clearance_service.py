import logging

from grpc import aio

from dto.request_clearance import ClearanceRequest
from dto.runway_action import RunwayActionRequest
from models.node import Node
from proto.tower_proto import tower_service_pb2 as pb2
from services.assign_airports_service import AssignAirportsService
from services.cluster_state import ClusterState
from services.tower_client import TowerClients

logger = logging.getLogger("gateway.routing")


class RoutingError(Exception):
    """A request the gateway cannot deliver to the owner tower (becomes an HTTP error)."""

    def __init__(self, http_status: int, code: str, message: str):
        super().__init__(message)
        self.http_status = http_status
        self.code = code
        self.message = message


def token_to_dict(token: pb2.Token | None) -> dict | None:
    if token is None:
        return None
    return {"epoch": token.epoch, "counter": token.counter, "display": f"T {token.epoch}.{token.counter}"}


class ClearanceService:
    """Routes clearance requests to the tower that owns the airport.

    The gateway decides nothing about runways: it only finds the owner (routing table
    computed from the ring) and forwards the call with a 1 s deadline. If the tower
    answers NOT_OWNER (it has not received its assignment yet), the gateway resends the
    current assignment and retries once.
    """

    def __init__(self, state: ClusterState, towers: TowerClients, assigner: AssignAirportsService):
        self.state = state
        self.towers = towers
        self.assigner = assigner

    async def request_clearance(self, dto: ClearanceRequest) -> dict:
        request = pb2.ClearanceRequest(airport=dto.airport, runway=dto.runway, callsign=dto.callsign,
                                       type=pb2.ClearanceType.Value(dto.type))
        owner, response = await self._call(dto.airport, "RequestClearance", request,
                                           not_owner=pb2.CLEARANCE_NOT_OWNER)
        result = {
            "status": pb2.ClearanceStatus.Name(response.status).removeprefix("CLEARANCE_"),
            "token": token_to_dict(response.token) if response.HasField("token") else None,
            "holder": response.holder or None,
            "lease_remaining_ms": response.lease_remaining_ms,
            "reason": response.reason or None,
            "node_id": response.node_id,
            "epoch": response.epoch,
        }
        self._log("REQUEST", dto.airport, dto.runway, dto.callsign, owner, result["status"], result["token"])
        return result

    async def enter_runway(self, dto: RunwayActionRequest) -> dict:
        return await self._runway_action("EnterRunway", "ENTER", dto)

    async def release_runway(self, dto: RunwayActionRequest) -> dict:
        return await self._runway_action("ReleaseRunway", "RELEASE", dto)

    async def _runway_action(self, rpc: str, label: str, dto: RunwayActionRequest) -> dict:
        request = pb2.RunwayActionRequest(
            airport=dto.airport, runway=dto.runway, callsign=dto.callsign,
            token=pb2.Token(epoch=dto.token.epoch, counter=dto.token.counter))
        owner, response = await self._call(dto.airport, rpc, request, not_owner=pb2.ACTION_NOT_OWNER)
        result = {
            "status": pb2.RunwayActionStatus.Name(response.status).removeprefix("ACTION_"),
            "current_token": token_to_dict(response.current_token) if response.HasField("current_token") else None,
            "holder": response.holder or None,
            "lease_remaining_ms": response.lease_remaining_ms,
            "node_id": response.node_id,
            "epoch": response.epoch,
        }
        self._log(label, dto.airport, dto.runway, dto.callsign, owner, result["status"], result["current_token"])
        return result

    async def _call(self, icao: str, rpc: str, request, not_owner: int) -> tuple[Node, object]:
        if icao not in self.state.airports:
            raise RoutingError(404, "UNKNOWN_AIRPORT", f"{icao} is not in the airport configuration")

        for attempt in (1, 2):
            owner = self.state.owner_of(icao)
            if owner is None:
                raise RoutingError(503, "NO_TOWERS", "no tower is available (membership not synced yet?)")
            if owner.status != "ALIVE":
                raise RoutingError(503, "OWNER_UNAVAILABLE", f"owner {owner.node_id} of {icao} is {owner.status}")
            try:
                response = await getattr(self.towers.stub(owner.address), rpc)(request, timeout=self.towers.timeout)
            except aio.AioRpcError as err:
                raise RoutingError(503, "OWNER_UNAVAILABLE",
                                   f"owner {owner.node_id} of {icao} did not answer ({err.code().name})") from err
            if response.status == not_owner and attempt == 1:
                logger.warning("NOT_OWNER             node=%s airport=%s -> resend assignment, retry once",
                               owner.node_id, icao)
                await self.assigner.push_assignments()
                continue
            return owner, response
        return owner, response

    @staticmethod
    def _log(label: str, airport: str, runway: str, callsign: str, owner: Node, status: str,
             token: dict | None) -> None:
        logger.info("ROUTED %-7s        %s %s %s -> %s: %s%s", label, airport, runway, callsign, owner.node_id,
                    status, f" {token['display']}" if token else "")
