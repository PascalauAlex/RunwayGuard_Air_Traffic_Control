from dataclasses import dataclass, field
from models.NodeStatusEnum import NodeStatusEnum
from models.Node import Node

@dataclass
class Registry:
    node_registry : dict[str,Node] = field(default_factory= dict)
    epoch : int = 0

    def check_node(self, node_id) -> bool:
        if self.node_registry.get(node_id,None):
            return True
        return False

    def get_node(self, node_id : str) -> Node | None:
        """ Returns a Node object or None if the node with node_id is present in the registry """
        return self.node_registry.get(node_id,None)

    def get_node_status(self, node_id : str) -> NodeStatusEnum | None:
        """ Return a NodeStatusEnum or None if the node with node_id is present in the registry """
        node = self.get_node(node_id)
        if node:
            return node.status
        else:
            return None

    def modify_node_status(self, node_id: str,  new_status : NodeStatusEnum):
        if type(new_status) != NodeStatusEnum:
            return
        if self.node_registry[node_id].status == new_status:
            print(f"Node : {self.node_registry[node_id]}")
            return
        self.node_registry[node_id].status = new_status