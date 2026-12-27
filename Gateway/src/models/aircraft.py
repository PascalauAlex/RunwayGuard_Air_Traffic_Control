from typing import Annotated

from pydantic import BaseModel, Field

from models.airport import Airport


class Aircraft(BaseModel):
    call_sign : str = ""
    manufacturer : str = ""
    model : str = ""
    type : str  = ""
    route : tuple[Airport,Airport]


    def get_destination(self):
        if self.route:
            return self.route[1]
        else:
            return None

    def get_departure(self):
        if self.route:
            return self.route[0]
        else:
            return None