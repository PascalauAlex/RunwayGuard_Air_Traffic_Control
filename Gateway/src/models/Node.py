from pydantic import BaseModel

class NodeModel(BaseModel):
    node_id : str = ""
    address : str = ""

