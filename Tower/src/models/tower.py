from dataclasses import dataclass, field
from models.airport import Airport


@dataclass
class Tower:
    node_id : str
    address : str
    epoch : int = 0
    airports : dict[str,Airport] = field(default_factory=dict)
