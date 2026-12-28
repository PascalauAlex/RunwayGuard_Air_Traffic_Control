from models.aircraft import Aircraft
from models.airport import Airport

class TestAircraftModel:
    # ============================== HAPPY PATH =====================================
    def test_aicraft_creation(self, create_airports):
        aircraft = Aircraft(call_sign="TEST",manufacturer="Airbus",model="A320",type="Commercial",route=(create_airports))
        assert (aircraft.call_sign == "TEST"
                and aircraft.manufacturer == "Airbus"
                and aircraft.model == "A320"
                and aircraft.type == "Commercial"
                and aircraft.route == create_airports
                )

    def test_get_destination(self,create_test_aicraft: Aircraft, create_airports : tuple[Airport,Airport]):
        airports = create_airports
        aircraft = create_test_aicraft
        destination = aircraft.get_destination()
        assert type(destination) == Airport
        assert (destination.icao_code == airports[1].icao_code
                and destination.name == airports[1].name
                and destination.coordinates == airports[1].coordinates
                and destination.elevation_ft == airports[1].elevation_ft
                and destination.location == airports[1].location
                and destination.serves == airports[1].serves
                and destination.runways == airports[1].runways)

    # ============================== WRONG PARAMETERS =====================================




