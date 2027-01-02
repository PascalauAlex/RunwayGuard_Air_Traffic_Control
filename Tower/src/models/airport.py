from dataclasses import dataclass, field
from models.runway import Runway


@dataclass
class Airport:
    icao_code : str
    iata_code : str = ""
    name : str = ""
    coordinates : tuple[float,float] | None = None
    # Key : runway name, e.g. "08R/26L"
    runways : dict[str,Runway] = field(default_factory=dict)
