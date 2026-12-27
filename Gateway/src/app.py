# ======================================================================================================================
# FASTAPI GATEWAY
# AUTHOR : PASCALAU ALEXANDRU MARIAN
# ======================================================================================================================
import asyncio
import json
from contextlib import asynccontextmanager
from fastapi import FastAPI, Response, status, Depends
from datetime import datetime, UTC
from consistent_hashing import ConsistentHashRing
from dto.request_clearance import ClearanceRequest
from services.clearance_service import ClearanceService
from services.membership_client_service import get_nodes, watch_membership


@asynccontextmanager
async def lifespan(app :FastAPI):
    nodes = await get_nodes()
    print(f"Discovered : {len(nodes)} nodes.\n")
    for n in nodes:
        print(f"{n}")

    consistent_hash_ring = ConsistentHashRing()
    try:
        consistent_hash_ring.register_all_nodes(nodes)
    except ValueError as err:
        print(err)
    # Create an async task to watch the node membership from the registry
    asyncio.create_task(watch_membership(consistent_ring=consistent_hash_ring))
    yield



app = FastAPI(title="Gateway",lifespan=lifespan)


# Health check for Gateway
@app.get("/health")
async def health_check():
    payload = {
        "status":"healthy",
        "timestamp": str(datetime.now(tz=UTC))
    }
    payload = json.dumps(payload)
    return Response(content=payload, status_code=status.HTTP_200_OK, headers={"Content-Type":"application/json"})


@app.get("/get-clearence")
async def get_clearance(clearance_request: ClearanceRequest):
    aircraft = clearance_request.aircraft
    airport = clearance_request.airport
    clearance_service = ClearanceService(aircraft=aircraft, airport=airport)





