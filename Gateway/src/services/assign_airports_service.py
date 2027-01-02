import asyncio
import logging

from grpc import aio

from models.airport import Airport
from models.node import Node
from proto.tower_proto import tower_service_pb2
from services.cluster_state import ClusterState
from services.tower_client import TowerClients

logger = logging.getLogger("gateway.assign")


def airport_to_pb(airport: Airport) -> tower_service_pb2.Airport:
    return tower_service_pb2.Airport(
        icao_code=airport.icao_code,
        iata_code=airport.iata_code,
        name=airport.name,
        serves=airport.serves,
        location=airport.location,
        coordinates=tower_service_pb2.Coordinates(
            latitude=airport.coordinates.latitude,
            longitude=airport.coordinates.longitude,
        ),
        elevation_ft=airport.elevation_ft,
        runways=[tower_service_pb2.Runway(name=r.name, surface=r.surface) for r in airport.runways],
    )


class AssignAirportsService:
    """Sends every tower the airports it owns in the current epoch (gRPC client of TowerService)."""

    def __init__(self, state: ClusterState, towers: TowerClients):
        self.state = state
        self.towers = towers

    async def push_assignments(self) -> dict[str, bool]:
        """AssignAirports to every member, in parallel. Returns node_id -> success."""
        epoch = self.state.epoch
        calls = {}
        for node_id, airports in self.state.assignments().items():
            member = self.state.members[node_id]
            request = tower_service_pb2.AssignAirportsRequest(
                epoch=epoch, node_id=node_id, airports=[airport_to_pb(a) for a in airports])
            calls[node_id] = self._assign_one(member, request)
        results = await asyncio.gather(*calls.values())
        return dict(zip(calls.keys(), results))

    async def _assign_one(self, member: Node, request: tower_service_pb2.AssignAirportsRequest) -> bool:
        icao_codes = [airport.icao_code for airport in request.airports]
        try:
            response = await self.towers.stub(member.address).AssignAirports(request, timeout=self.towers.timeout)
        except aio.AioRpcError as err:
            logger.warning("ASSIGN_FAILED         node=%s epoch=%s code=%s", member.node_id, request.epoch,
                           err.code().name)
            return False
        logger.info("AIRPORTS_ASSIGNED     node=%s epoch=%s airports=%s applied=%s", member.node_id,
                    request.epoch, icao_codes, response.applied)
        return True
