from pydantic import BaseModel


class Runway(BaseModel):
    name : str = ""
    surface : str = ""