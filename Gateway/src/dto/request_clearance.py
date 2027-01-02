from typing import Literal

from pydantic import BaseModel, Field


class ClearanceRequest(BaseModel):
    """Body of POST /clearance/request."""
    airport: str = Field(min_length=4, max_length=4, examples=["LRCL"], description="ICAO code")
    runway: str = Field(min_length=1, examples=["07/25"], description="Physical runway, both ends")
    callsign: str = Field(min_length=1, examples=["ROT123"])
    type: Literal["TAKEOFF", "LANDING"] = "TAKEOFF"
