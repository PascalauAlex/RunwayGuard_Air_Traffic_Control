# ======================================================================================================================
# FASTAPI GATEWAY
# AUTHOR : PASCALAU ALEXANDRU MARIAN
#
# Run (from Gateway/src):  uv run uvicorn app:app --host 0.0.0.0 --port 8000
# Swagger UI:              http://localhost:8000/docs
# ======================================================================================================================
import asyncio
import json
import logging
from contextlib import asynccontextmanager, suppress
from datetime import UTC, datetime

from fastapi import FastAPI, HTTPException, Request, status
from grpc import aio

from config import load_config
from dto.request_clearance import ClearanceRequest
from dto.runway_action import RunwayActionRequest
from models.airport import Airport
from proto.tower_proto import tower_service_pb2 as pb2
from services.assign_airports_service import AssignAirportsService
from services.clearance_service import ClearanceService, RoutingError, token_to_dict
from services.cluster_state import ClusterState
from services.membership_client_service import watch_membership
from services.tower_client import TowerClients

logging.basicConfig(level=logging.INFO, format="%(asctime)s.%(msecs)03d %(message)s", datefmt="%H:%M:%S")
logger = logging.getLogger("gateway")

CONFIG = load_config()


def get_airports_from_config() -> dict:
    with open(CONFIG.airports_file, "r", encoding="utf-8") as file:
        return json.load(file)


def load_airports() -> list[Airport]:
    airports = [Airport(**airport) for airport in get_airports_from_config()["airports"]]
    if not airports:
        raise RuntimeError(f"No airports in {CONFIG.airports_file}")
    return airports


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Shared state for the whole application (one event loop, so no locks are needed)
    state = ClusterState(load_airports(), virtual_nodes=CONFIG.virtual_nodes)
    towers = TowerClients(timeout=CONFIG.rpc_timeout)
    assigner = AssignAirportsService(state, towers)
    app.state.cluster = state
    app.state.towers = towers
    app.state.clearance = ClearanceService(state, towers, assigner)

    # Background task: follows WatchMembership for as long as the gateway runs,
    # updates the ring and sends AssignAirports to the towers after every change.
    # Keep a reference: the event loop only holds tasks weakly.
    watcher = asyncio.create_task(watch_membership(state, assigner, CONFIG), name="membership-watcher")
    app.state.background_tasks = {watcher}
    logger.info("GATEWAY_STARTED       membership=%s airports=%s", CONFIG.membership_address, sorted(state.airports))

    yield  # the application serves requests here

    watcher.cancel()
    with suppress(asyncio.CancelledError):
        await watcher
    await towers.close()
    logger.info("GATEWAY_STOPPED")


app = FastAPI(title="RunwayGuard Gateway", lifespan=lifespan)


def _routing_error(err: RoutingError) -> HTTPException:
    return HTTPException(status_code=err.http_status, detail={"code": err.code, "message": err.message})


# ------------------------------------------------------------------------------------------------ info

@app.get("/health", status_code=status.HTTP_200_OK, description="Health check for the API GATEWAY")
async def health_check():
    return {"status": "healthy", "timestamp": str(datetime.now(tz=UTC))}


@app.get("/airports", description="Airports and runways from the configuration file")
async def get_airports():
    return get_airports_from_config()


@app.get("/cluster", description="Members, epoch and the routing table (airport -> tower) computed from the ring")
async def get_cluster(request: Request):
    return request.app.state.cluster.snapshot()


@app.get("/runways", description="State of every runway, asked from every ALIVE tower (GetRunways)")
async def get_runways(request: Request):
    state: ClusterState = request.app.state.cluster
    towers: TowerClients = request.app.state.towers
    alive = [node for node in state.members.values() if node.status == "ALIVE"]

    async def ask(node):
        try:
            response = await towers.stub(node.address).GetRunways(pb2.GetRunwaysRequest(), timeout=towers.timeout)
        except aio.AioRpcError as err:
            return {"node_id": node.node_id, "error": err.code().name}
        return {
            "node_id": response.node_id,
            "epoch": response.epoch,
            "runways": [{
                "airport": r.airport,
                "runway": r.runway,
                "status": pb2.RunwayStatus.Name(r.status).removeprefix("RUNWAY_"),
                "holder": r.holder or None,
                "token": token_to_dict(r.token) if r.HasField("token") else None,
                "lease_remaining_ms": r.lease_remaining_ms,
            } for r in response.runways],
        }

    return {"epoch": state.epoch, "towers": await asyncio.gather(*(ask(node) for node in alive))}


# ------------------------------------------------------------------------------------------------ clearance

@app.post("/clearance/request", description="Ask for a runway. Routed to the tower that owns the airport.")
async def request_clearance(body: ClearanceRequest, request: Request):
    try:
        return await request.app.state.clearance.request_clearance(body)
    except RoutingError as err:
        raise _routing_error(err) from err


@app.post("/clearance/enter", description="The aircraft is on the runway (needs the current token).")
async def enter_runway(body: RunwayActionRequest, request: Request):
    try:
        return await request.app.state.clearance.enter_runway(body)
    except RoutingError as err:
        raise _routing_error(err) from err


@app.post("/clearance/release", description="Runway vacated (needs the current token).")
async def release_runway(body: RunwayActionRequest, request: Request):
    try:
        return await request.app.state.clearance.release_runway(body)
    except RoutingError as err:
        raise _routing_error(err) from err
