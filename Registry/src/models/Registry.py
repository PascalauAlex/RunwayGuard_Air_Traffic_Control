import threading
from dataclasses import dataclass, field
from models.NodeStatusEnum import NodeStatusEnum
from models.Node import Node

@dataclass
class Registry:
    node_registry : dict[str,Node] = field(default_factory= dict)
    epoch : int = 0
    _lock : threading.RLock = field(default_factory=threading.RLock, repr=False, compare=False)

    def check_node(self, node_id: str) -> bool:
        with self._lock:
            return node_id in self.node_registry

    def get_node(self, node_id : str) -> Node | None:
        """ Returns a Node object or None if the node with node_id is present in the registry """
        with self._lock:
            return self.node_registry.get(node_id,None)


    def get_node_status(self, node_id: str) -> NodeStatusEnum | None:
        """Returns the node's status or None if node_id is not in the registry."""
        with self._lock:
            node = self.node_registry.get(node_id)
            return node.status if node else None

    def add_node(self,node:Node):
        with self._lock:
            self.node_registry[node.node_id] = node

    def get_all_nodes(self) -> list[Node]:
        """Snapshot of all nodes; safe to iterate while other threads modify the registry."""
        with self._lock:
            return list(self.node_registry.values())

    def modify_node_status(self, node_id: str, new_status: NodeStatusEnum) -> None:
        if not isinstance(new_status, NodeStatusEnum):
            return
        with self._lock:
            node = self.node_registry.get(node_id)
            if node is None or node.status == new_status:
                return
            node.status = new_status

    def record_heartbeat(self,node_id : str, now: float) -> float | None:
        with self._lock:
            node = self.get_node(node_id=node_id)
            if node is None:
                return None
            elapsed = now - node.last_heartbeat
            node.last_heartbeat = now
            return elapsed

    def empty_node_registry(self) -> bool:
        with self._lock:
            return len(self.node_registry) < 1

    def get_all_alive_nodes(self):
        with self._lock:
            if self.empty_node_registry():
                return None
            alive_nodes : list[Node] = []
            for node in self.node_registry.values():
                if node.status == NodeStatusEnum.ALIVE:
                    alive_nodes.append(node)
            return alive_nodes

