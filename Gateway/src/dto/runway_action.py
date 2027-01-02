from pydantic import BaseModel, Field


class TokenDTO(BaseModel):
    """Fencing token as returned by /clearance/request (`display` is ignored on input)."""
    epoch: int = Field(ge=0)
    counter: int = Field(ge=0)


class RunwayActionRequest(BaseModel):
    """Body of POST /clearance/enter and POST /clearance/release."""
    airport: str = Field(min_length=4, max_length=4, examples=["LRCL"])
    runway: str = Field(min_length=1, examples=["07/25"])
    callsign: str = Field(min_length=1, examples=["ROT123"])
    token: TokenDTO
