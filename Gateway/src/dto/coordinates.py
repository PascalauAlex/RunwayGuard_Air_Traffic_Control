from typing import Annotated

from pydantic import BaseModel


class Coordinates(BaseModel):
    latitude : float= 0.0
    longitude : float= 0.0