from consistent_hashing import ConsistentHashRing
from dto.coordinates import Coordinates
from models.aircraft import Aircraft
from models.airport import Airport
from models.runway import Runway
import pytest

@pytest.fixture
def create_airports() -> tuple[Airport,Airport]:
    henri_coanda = Airport(
        icao_code="LROP",
        iata_code="OTP",
        name="Bucharest Henri Coandă International Airport",
        serves="Bucharest, Romania",
        location="Otopeni, Ilfov County, Romania",
        coordinates=Coordinates(
            latitude=44.57111,
            longitude=26.08500),
        elevation_ft=314,
        runways=[
            Runway(name="08R/26L",surface="concrete")
        ]
    )
    avram_iancu = Airport(
        icao_code="LRCL",
        iata_code="CLJ",
        name="Avram Iancu Cluj International Airport",
        serves="Cluj-Napoca, Romania",
        location="Someșeni, Cluj-Napoca, Romania",
        coordinates=Coordinates(
            latitude=46.78917,
            longitude=23.69222,
        ),
        elevation_ft=1039,
        runways=[
            Runway(name="07/25",
                   surface="concrete"
            ),
        ]
    )
    return henri_coanda, avram_iancu

@pytest.fixture
def create_test_aicraft(create_airports) -> Aircraft:
    return Aircraft(
        call_sign="WZZ",
        manufacturer="Airbus",
        model="A320",
        type="Commercial",
        route=create_airports)

@pytest.fixture
def create_hash_ring() -> ConsistentHashRing:
    return ConsistentHashRing()