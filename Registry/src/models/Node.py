from dataclasses import dataclass
from models.NodeStatusEnum import NodeStatusEnum

@dataclass
class Node:
    node_id : str
    address : str
    status : NodeStatusEnum = NodeStatusEnum.ALIVE
    last_heartbeat : float = 0.0



