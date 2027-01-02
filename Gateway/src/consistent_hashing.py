import bisect
import hashlib


class ConsistentHashRing:
    """Consistent hashing with virtual nodes.

    Every server is placed `count` times on a circle of 64-bit positions; a key belongs
    to the first virtual node found clockwise from the key's position (wrapping around).
    Removing a server moves only the keys that server owned; adding one moves only the
    keys that land on its new positions.
    """

    def __init__(self, count: int = 16):
        if count <= 0:
            raise ValueError("Virtual node count must be positive")
        self.virtual_nodes = count
        self.ring = []  # ordered list of (position, virtual node id)
        self.servers = set()
        self.node_map = {}

    @staticmethod
    def get_hash(value: str) -> int:
        """First 8 bytes of SHA-256, as an unsigned 64-bit position on the ring.

        Stable across runs and machines (unlike Python's hash()). FNV-1a was replaced:
        for short, similar keys such as "LRCL" / "LROP" its positions fell next to each
        other, so every airport landed on the same tower.
        """
        return int.from_bytes(hashlib.sha256(value.encode("utf-8")).digest()[:8], "big")

    @staticmethod
    def replica_id(server, index):
        return f"{len(server)}:{server}:{index}"

    def add_server(self, server):
        if server in self.servers:
            return
        self.servers.add(server)
        for i in range(self.virtual_nodes):
            vnode_id = self.replica_id(server, i)
            bisect.insort(self.ring, (self.get_hash(vnode_id), vnode_id))
            self.node_map[vnode_id] = server

    def remove_server(self, server):
        if server not in self.servers:
            return
        self.servers.remove(server)
        for i in range(self.virtual_nodes):
            vnode_id = self.replica_id(server, i)
            if vnode_id in self.node_map:
                self.ring.remove((self.get_hash(vnode_id), vnode_id))
                del self.node_map[vnode_id]

    def get_server(self, key) -> str:
        """Owner of `key`: first virtual node clockwise from the key's position."""
        if not self.ring:
            return ""
        idx = bisect.bisect_left(self.ring, (self.get_hash(key), ""))
        if idx == len(self.ring):
            idx = 0  # past the last position: wrap around to the start of the circle
        return self.node_map[self.ring[idx][1]]

    def register_all_nodes(self, nodes):
        if len(nodes) == 0:
            raise ValueError("No nodes to be registered")
        for node in nodes:
            self.add_server(server=node.node_id)

    def get_registered_servers(self):
        if not self.servers:
            return None
        return self.servers
