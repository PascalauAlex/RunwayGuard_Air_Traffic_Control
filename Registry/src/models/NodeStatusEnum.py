from enum import Enum


class NodeStatusEnum(Enum):
    ALIVE  = "active"
    SUSPECT = "suspect"
    DEAD = "dead"
