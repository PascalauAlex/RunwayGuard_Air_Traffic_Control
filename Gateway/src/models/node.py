from pydantic import BaseModel

class Node(BaseModel):
    node_id : str = ""
    address : str = ""

