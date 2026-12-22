# ======================================================================================================================
# FASTAPI GATEWAY
# AUTHOR : PASCALAU ALEXANDRU MARIAN
# ======================================================================================================================
import asyncio
import json
from contextlib import asynccontextmanager
from fastapi import FastAPI, Response, status, Depends
from datetime import datetime, UTC
from services.membership_client_service import get_nodes, watch_membership


@asynccontextmanager
async def lifespan(app :FastAPI):
    nodes = await get_nodes()
    print(f"Discovered : {len(nodes)} nodes.\n")
    for n in nodes:
        print(f"{n}")
    asyncio.create_task(watch_membership())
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

@app.get("/nodes_stats")
async def node_stats():
    await watch_membership()




