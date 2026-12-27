from consistent_hashing import ConsistentHashRing
from models.aircraft import Aircraft
from models.airport import Airport


class ClearanceService:
    def __init__(self, aircraft : Aircraft, airport : Airport, consistent_ring : ConsistentHashRing):
        self.aircraft = aircraft
        self.airport = airport
        self.consistent_ring : ConsistentHashRing = consistent_ring

    def _get_servers_from_ring(self):
        return self.consistent_ring.get_registered_servers()


    async def get_clearance(self):
        servers = self._get_servers_from_ring()
        if servers is None:
            print(f"Clearance could not be processed, there's no servers into the ring.")
            return




