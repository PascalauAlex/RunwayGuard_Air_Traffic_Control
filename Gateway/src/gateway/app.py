import json
from contextlib import asynccontextmanager

from fastapi import FastAPI, Response, status
from datetime import datetime, UTC

app = FastAPI(title="Gateway")

@asynccontextmanager
def lifecycle():
    pass



# Health check for Gateway
@app.get("/health")
async def health_check():
    payload = {
        "status":"healthy",
        "timestamp": str(datetime.now(tz=UTC))
    }
    payload = json.dumps(payload)
    return Response(content=payload, status_code=status.HTTP_200_OK, headers={"Content-Type":"application/json"})



