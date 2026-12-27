from consistent_hashing import ConsistentHashRing
import grpc.aio
from grpc import aio
from proto.tower_proto import tower_service_pb2, tower_service_pb2_grpc
from models.airport import Airport
from concurrent import futures


def distribute_airports(
    airports: list[Airport], consistent_hash_ring: ConsistentHashRing
):
    # Create a dictionary to keep track of airport distribution between towers
    airport_distribution: dict[str, list[Airport]] = dict()
    for airport in airports:
        # As a key in get_server method we use the icao_code for looking witch
        # tower will take the specified airport
        server = consistent_hash_ring.get_server(airport.icao_code)
        airport_distribution[server].append(airport)
    return airport_distribution


class AssignAirportsService(tower_service_pb2_grpc.TowerServiceServicer):
    def __init__(self, airports: list[Airport], consistent_hashing: ConsistentHashRing):
        self.consistent_hash_ring = consistent_hashing
        self.airports = airports

    def AssignAirports(self, request, context):
        # Get the airport distribution by node
        distributed_airports_dict = distribute_airports(
            airports=self.airports, consistent_hash_ring=self.consistent_hash_ring
        )

        # TODO : Change from broadcast to a individual message to the responsible icao_code
        for server in distributed_airports_dict:
            airport_list = distributed_airports_dict[server]
            grpc_airport_list = []
            for airp in airport_list:
                grpc_airport_list.append(
                    tower_service_pb2.Airport(
                        icao_code=airp.icao_code,
                        iata_code=airp.iata_code,
                        name=airp.name,
                        serves=airp.serves,
                        location=airp.location,
                        coordinates=tower_service_pb2.Coordinates(
                            latitude=airp.coordinates.latitude,
                            longitude=airp.coordinates.longitude,
                        ),
                        elevation_ft=airp.elevation_ft,
                        runways=[
                            tower_service_pb2.Runway(name=r.name, surface=r.surface)
                            for r in airp.runways
                        ],
                    )
                )

            return tower_service_pb2.AirportList(
                airport_list=airport_list, node_id=server
            )


async def assign_airports_grpc_server(
    airports: list[Airport],
    consistent_ring: ConsistentHashRing,
    target: str = "localhost:50056",
):
    server = aio.server(futures.ThreadPoolExecutor(max_workers=10))

    tower_service_pb2_grpc.add_TowerServiceServicer_to_server(
        servicer=AssignAirportsService(
            airports=airports, consistent_hashing=consistent_ring
        ),
        server=server,
    )
    server.add_insecure_port(address=target)
    await server.start()
    await server.wait_for_termination()
