from dataclasses import dataclass
from models.runway import Runway


@dataclass
class Airport:
    icao_code : str
    iata_code : str
    name : str
    coordinates : tuple[float,float]
    runways : list[Runway]
