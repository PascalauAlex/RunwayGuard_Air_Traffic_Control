import json
from contextlib import asynccontextmanager

import grpc.aio
from fastapi import FastAPI, Response, status
from datetime import datetime, UTC
from services.membership_client_service import get_nodes


@asynccontextmanager
async def lifespan(app :FastAPI):
    try:
        nodes = await get_nodes()
    except grpc.aio.AioRpcError as e:
        print(e)
    yield nodes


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



