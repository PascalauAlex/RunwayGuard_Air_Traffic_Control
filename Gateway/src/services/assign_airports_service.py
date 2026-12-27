from consistent_hashing import ConsistentHashRing
import grpc.aio
from grpc import aio

from models.airport import Airport


async def assign_airports(airports : list[Airport] ,consistent_hash_ring :ConsistentHashRing):
    # Create a dictionary to keep track of airport distribution between towers
    airport_distribution : dict[str,list[Airport]] = dict()
    for airport in airports:
        server = consistent_hash_ring.get_server(airport.icao_code)
        airport_distribution[server].append(airport)
    






