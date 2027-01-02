import json
from pathlib import Path

import pytest

from models.airport import Airport
from models.node import Node
from services.cluster_state import ClusterState

AIRPORTS_FILE = Path(__file__).resolve().parents[2] / "src" / "airports.json"


@pytest.fixture
def state() -> ClusterState:
    airports = [Airport(**a) for a in json.loads(AIRPORTS_FILE.read_text(encoding="utf-8"))["airports"]]
    cluster = ClusterState(airports, virtual_nodes=16)
    cluster.apply_snapshot([Node(node_id=f"tower-{i}", address=f"localhost:5006{i}") for i in (1, 2, 3)], epoch=3)
    return cluster


def test_snapshot_gives_every_airport_an_owner(state):
    assert state.synced and state.epoch == 3
    assert set(state.owners) == {"LRCL", "LROP", "LRTR", "LRIA", "LRSB"}
    assert set(state.owners.values()) <= {"tower-1", "tower-2", "tower-3"}
    assigned = [icao for airports in state.assignments().values() for icao in (a.icao_code for a in airports)]
    assert sorted(assigned) == sorted(state.owners)


def test_dead_tower_moves_only_its_own_airports(state):
    before = dict(state.owners)
    victim = max(set(before.values()), key=lambda node: list(before.values()).count(node))
    moved = state.node_dead(victim, epoch=4)

    assert state.epoch == 4
    assert moved == sorted(icao for icao, node in before.items() if node == victim)
    for icao, node in before.items():
        if node != victim:
            assert state.owners[icao] == node
    assert victim not in state.assignments()


def test_suspect_keeps_owners_but_marks_owner_unavailable(state):
    owners = dict(state.owners)
    node = state.owners["LRCL"]
    state.node_suspect(node)
    assert state.owners == owners
    assert state.owner_of("LRCL").status == "SUSPECT"
    state.node_recovered(node)
    assert state.owner_of("LRCL").status == "ALIVE"


def test_rejoin_restores_the_original_ownership(state):
    before = dict(state.owners)
    victim = state.owners["LROP"]
    state.node_dead(victim, epoch=4)
    state.node_joined(victim, "localhost:50069", epoch=5)
    assert state.owners == before
    assert state.members[victim].address == "localhost:50069"


def test_every_member_gets_an_assignment_even_when_empty(state):
    state.node_joined("tower-9", "localhost:50069", epoch=4)
    assignments = state.assignments()
    assert set(assignments) == {"tower-1", "tower-2", "tower-3", "tower-9"}
