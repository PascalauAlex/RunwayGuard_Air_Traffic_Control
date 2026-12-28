# ======================================================================================================================
# FASTAPI GATEWAY
# AUTHOR : PASCALAU ALEXANDRU MARIAN
# ======================================================================================================================
import asyncio
import json
from contextlib import asynccontextmanager
from fastapi import FastAPI, Response, status
from datetime import datetime, UTC
from models.node import Node
from grpc import RpcError

from consistent_hashing import ConsistentHashRing
from dto.request_clearance import ClearanceRequest
from models.airport import Airport
from services.assign_airports_service import AssignAirportsService

from services.clearance_service import ClearanceService
from services.membership_client_service import get_nodes, watch_membership
from pathlib import Path


CURRENT_DIRECTORY = Path(__file__).resolve().parent
airport_config_files = CURRENT_DIRECTORY / "airports.json"

def get_airports_from_config():
    with open(airport_config_files, "r") as file:
        airports = json.load(file)
    return airports


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Get the available nodes from registry
    # One time request, gRPC method call used for discovering available nodes
    nodes = await get_nodes()
    print(f"Discovered : {len(nodes)} nodes.\n")
    # Create a node list
    # TODO : Keep track and update everywhere this node_list
    node_list = []
    for n in nodes:
        node_list.append(Node(node_id=n.node_id,address=n.address))
        print(f"{n}")

    # Instantiate a global consistent hash ring, witch will be used across all components
    consistent_hash_ring = ConsistentHashRing()
    try:
        # Try to register all discovered nodes into the consisten hash ring
        consistent_hash_ring.register_all_nodes(nodes)
        print("=" * 50)
        print("\n All nodes were registered in the [HASH RING]")
    except ValueError as err:
        print(err)

    # Create an async task to watch the node membership from the registry
    # This method will act on the consistent hash ring depending on event types
    # fetched from the registry server
    asyncio.create_task(watch_membership(consistent_ring=consistent_hash_ring))
    airports = []
    if consistent_hash_ring.servers:
        # Get available airports from the configuration file
        airports = get_airports_from_config()
        print("AIRPORTS WERE READ FROM FILE...")
    if not airports:
        raise Exception("No airports in config file")

    # ====================================================================================================
    # ASSIGN AIRPORT TO NODES
    assign_airports_service = AssignAirportsService(airports = airports, consistent_hash_ring = consistent_hash_ring, node_list= node_list)
    # try:
    #   await (
    #     airports=airports, consistent_ring=consistent_hash_ring
    #   )
    # except RpcError as err:
    #     print(err)


app = FastAPI(title="Gateway", lifespan=lifespan)


# Health check for Gateway
@app.get(
    "/health",
    status_code=status.HTTP_200_OK,
    description="Health check for the API GATEWAY",
)
async def health_check():
    payload = {"status": "healthy", "timestamp": str(datetime.now(tz=UTC))}
    payload = json.dumps(payload)
    return Response(
        content=payload,
        status_code=status.HTTP_200_OK,
        headers={"Content-Type": "application/json"},
    )


@app.get("/airports")
async def get_airports():
    airports = get_airports_from_config()
    return airports


@app.get(
    "/get-clearence",
    description="Get clearance endpoint, responsible for "
    "routing the departure request, "
    "for a specific aircraft and airport information.",
)
async def get_clearance(clearance_request: ClearanceRequest):
    aircraft = clearance_request.aircraft
    airport = clearance_request.airport
    clearance_service = ClearanceService(aircraft=aircraft, airport=airport)
    clearance_response = clearance_service.get_clearance()

