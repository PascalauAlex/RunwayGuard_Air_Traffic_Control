import logging

from consistent_hashing import ConsistentHashRing
from models.airport import Airport
from models.node import Node

logger = logging.getLogger("gateway.cluster")


class ClusterState:
    """What the gateway knows about the cluster: members, epoch, ring and routing table.

    Pure state, no gRPC. It lives in the FastAPI event loop: every method runs without
    an `await` in the middle, so no lock is needed (one thread, no interleaving).

    The gateway is the only place that computes the ring, so the towers can never
    disagree about who owns an airport.
    """

    def __init__(self, airports: list[Airport], virtual_nodes: int = 16):
        self.airports: dict[str, Airport] = {airport.icao_code: airport for airport in airports}
        self.virtual_nodes = virtual_nodes
        self.members: dict[str, Node] = {}
        self.epoch = 0
        self.ring = ConsistentHashRing(virtual_nodes)
        self.owners: dict[str, str] = {}      # ICAO -> node_id (routing table)
        self.synced = False                   # True after the first snapshot from the registry

    # ------------------------------------------------------------ membership changes
    # Each method returns the airports whose owner changed.

    def apply_snapshot(self, nodes: list[Node], epoch: int) -> list[str]:
        self.members = {node.node_id: node for node in nodes}
        self.ring = ConsistentHashRing(self.virtual_nodes)
        for node in nodes:
            self.ring.add_server(node.node_id)
        self.epoch = epoch
        self.synced = True
        return self._recompute_owners()

    def node_joined(self, node_id: str, address: str, epoch: int) -> list[str]:
        self.members[node_id] = Node(node_id=node_id, address=address, status="ALIVE")
        self.ring.add_server(node_id)
        self.epoch = epoch
        return self._recompute_owners()

    def node_dead(self, node_id: str, epoch: int) -> list[str]:
        self.members.pop(node_id, None)
        self.ring.remove_server(node_id)
        self.epoch = epoch
        return self._recompute_owners()

    def node_suspect(self, node_id: str) -> None:
        if node_id in self.members:
            self.members[node_id].status = "SUSPECT"

    def node_recovered(self, node_id: str) -> None:
        if node_id in self.members:
            self.members[node_id].status = "ALIVE"

    # ------------------------------------------------------------ queries

    def owner_of(self, icao: str) -> Node | None:
        node_id = self.owners.get(icao)
        return self.members.get(node_id) if node_id else None

    def assignments(self) -> dict[str, list[Airport]]:
        """Airports per member. Members without airports get an empty list, so a tower
        that lost all its airports is told so."""
        result: dict[str, list[Airport]] = {node_id: [] for node_id in self.members}
        for icao, node_id in self.owners.items():
            result[node_id].append(self.airports[icao])
        return result

    def snapshot(self) -> dict:
        return {
            "synced": self.synced,
            "epoch": self.epoch,
            "members": [node.model_dump() for node in self.members.values()],
            "owners": dict(sorted(self.owners.items())),
            "assignments": {node_id: [a.icao_code for a in airports]
                            for node_id, airports in sorted(self.assignments().items())},
        }

    # ------------------------------------------------------------ helpers

    def _recompute_owners(self) -> list[str]:
        old = self.owners
        if self.ring.servers:
            self.owners = {icao: self.ring.get_server(icao) for icao in self.airports}
        else:
            self.owners = {}
        return sorted(icao for icao in self.airports if old.get(icao) != self.owners.get(icao))
