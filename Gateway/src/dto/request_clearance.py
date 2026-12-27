

from pydantic import BaseModel, ConfigDict

from models.aircraft import Aircraft
from models.airport import Airport


class ClearanceRequest(BaseModel):
    aircraft : Aircraft
    airport : Airport

    model_config = ConfigDict()
