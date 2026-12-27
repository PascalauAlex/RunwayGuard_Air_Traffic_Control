import bisect


class ConsistentHashRing:
    def __init__(self, count : int = 3):
        if count <= 0:
            raise ValueError("Virtual node count must be positive")
        self.virtual_nodes = count
        self.ring = [] # ordered list by hash
        self.servers = set()
        self.node_map = {}


    # TODO : Implement the hash function with SHA-256 for better load distribution between nodes
    @staticmethod
    def get_hash(value : str):
        """ FNV-1a hash """
        result = 14695981039346656037
        for ch in value:
            result ^= ord(ch)
            result *= 1099511628211
        return result % 2 ** 64 # Limiting number of possible values



    @staticmethod
    def replica_id(server, index):
        return f"{len(server)}:{server}:{index}" # Returns a string containing the length of a number


    def add_server(self, server):
        if server in self.servers:
            return
        self.servers.add(server)
        for i in range(self.virtual_nodes):
            id = self.replica_id(server, i)
            hash_value = self.get_hash(id)
            bisect.insort(self.ring, (hash_value, id))
            self.node_map[id] = server

    def remove_server(self, server):
        if server not in self.servers:
            return
        self.servers.remove(server)
        for i in range(self.virtual_nodes):
            id = self.replica_id(server, i)
            if id in self.node_map:
                hash_value = self.get_hash(id)
                self.ring.remove((hash_value, id))
                del self.node_map[id]

    def get_server(self, key):
        if not self.ring:
            return ""
        hash_value = self.get_hash(key)
        idx = bisect.bisect(self.ring, (hash_value, "")) - 1
        return self.node_map[self.ring[idx][1]]

    def register_all_nodes(self, nodes ):
        if len(nodes) == 0:
            raise ValueError("No nodes to be registered")
        for node in nodes:
            server = node.node_id
            self.add_server(server=server)
            print(f"Node : {server} was registered into the ring")

    def get_registered_servers(self):
        if not self.servers:
            return None
        return self.servers
