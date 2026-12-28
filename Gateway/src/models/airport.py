from pydantic import BaseModel
from dto.coordinates import Coordinates
from models.runway import Runway

class Airport(BaseModel):
    # TODO : Enforce mandatory attributes
    icao_code : str = ""
    iata_code : str = ""
    name : str = ""
    serves : str = ""
    location : str = ""
    coordinates : Coordinates
    elevation_ft : float | int = 0.0
    runways : list[Runway]


