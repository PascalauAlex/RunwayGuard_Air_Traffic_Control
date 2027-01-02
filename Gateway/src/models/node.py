from typing import Literal

from pydantic import BaseModel


class Node(BaseModel):
    node_id: str = ""
    address: str = ""
    # ALIVE: requests are routed to it. SUSPECT: still in the ring, but requests get 503.
    status: Literal["ALIVE", "SUSPECT"] = "ALIVE"
