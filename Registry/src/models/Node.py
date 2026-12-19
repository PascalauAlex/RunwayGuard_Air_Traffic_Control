from typing import NamedTuple, TypedDict
from models.NodeStatusEnum import NodeStatusEnum

class Node(TypedDict):
    node_id : str
    address : str
    status : NodeStatusEnum
    last_heartbeat : int
