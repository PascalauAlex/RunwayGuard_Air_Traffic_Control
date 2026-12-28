from models.airport import Airport


class TestAirportModel:


    def test_airport_creation(self,create_airports : tuple[Airport, Airport]):
        airport = create_airports[1]
        assert airport.icao_code == "LRCL"
