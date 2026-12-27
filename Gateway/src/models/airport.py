from typing import Annotated

from pydantic import BaseModel, Field

from dto.coordinates import Coordinates


class Airport(BaseModel):
    icao_code : str = ""
    iata_code : str = ""
    name : str = ""
    coordinates : Coordinates = Field(title="Airport Coordinates")



