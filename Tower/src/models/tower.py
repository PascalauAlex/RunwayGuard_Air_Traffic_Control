import threading
from dataclasses import dataclass, field

from models.airport import Airport


@dataclass
class Tower:
    """State of this tower process (one instance per process).

    `lock` protects `epoch` and the `airports` dict itself. Each runway has its own lock.
    """
    node_id: str
    address: str
    epoch: int = 0
    # Key: ICAO code, e.g. "LRCL"
    airports: dict[str, Airport] = field(default_factory=dict)
    lock: threading.Lock = field(default_factory=threading.Lock, repr=False, compare=False)
