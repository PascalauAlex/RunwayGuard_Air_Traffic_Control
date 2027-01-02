import pytest

from clearance import ClearanceManager
from models.airport import Airport
from models.runway import Runway
from models.tower import Tower


class FakeClock:
    """Monotonic clock the test moves by hand, so lease tests never sleep."""

    def __init__(self, start: float = 1000.0):
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def build_airport(icao: str, *runway_names: str) -> Airport:
    return Airport(icao_code=icao, runways={name: Runway(name=name) for name in runway_names})


@pytest.fixture
def make_airport():
    """make_airport("LROP", "08R/26L", "08L/26R") -> Airport with FREE runways."""
    return build_airport


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def manager(clock: FakeClock) -> ClearanceManager:
    """Tower at epoch 2 that owns LRCL (07/25) and LROP (08R/26L, 08L/26R)."""
    tower = Tower(node_id="tower-1", address="localhost:50061")
    mgr = ClearanceManager(tower, clock=clock, lease_seconds=10.0)
    mgr.assign_airports(2, [build_airport("LRCL", "07/25"), build_airport("LROP", "08R/26L", "08L/26R")])
    return mgr
