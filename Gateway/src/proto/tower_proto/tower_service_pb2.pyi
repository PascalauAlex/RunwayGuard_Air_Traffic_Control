from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class Coordinates(_message.Message):
    __slots__ = ("latitude", "longitude")
    LATITUDE_FIELD_NUMBER: _ClassVar[int]
    LONGITUDE_FIELD_NUMBER: _ClassVar[int]
    latitude: float
    longitude: float
    def __init__(self, latitude: _Optional[float] = ..., longitude: _Optional[float] = ...) -> None: ...

class Runway(_message.Message):
    __slots__ = ("name", "surface")
    NAME_FIELD_NUMBER: _ClassVar[int]
    SURFACE_FIELD_NUMBER: _ClassVar[int]
    name: str
    surface: str
    def __init__(self, name: _Optional[str] = ..., surface: _Optional[str] = ...) -> None: ...

class Airport(_message.Message):
    __slots__ = ("icao_code", "iata_code", "name", "serves", "location", "coordinates", "elevation_ft", "runways")
    ICAO_CODE_FIELD_NUMBER: _ClassVar[int]
    IATA_CODE_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    SERVES_FIELD_NUMBER: _ClassVar[int]
    LOCATION_FIELD_NUMBER: _ClassVar[int]
    COORDINATES_FIELD_NUMBER: _ClassVar[int]
    ELEVATION_FT_FIELD_NUMBER: _ClassVar[int]
    RUNWAYS_FIELD_NUMBER: _ClassVar[int]
    icao_code: str
    iata_code: str
    name: str
    serves: str
    location: str
    coordinates: Coordinates
    elevation_ft: float
    runways: _containers.RepeatedCompositeFieldContainer[Runway]
    def __init__(self, icao_code: _Optional[str] = ..., iata_code: _Optional[str] = ..., name: _Optional[str] = ..., serves: _Optional[str] = ..., location: _Optional[str] = ..., coordinates: _Optional[_Union[Coordinates, _Mapping]] = ..., elevation_ft: _Optional[float] = ..., runways: _Optional[_Iterable[_Union[Runway, _Mapping]]] = ...) -> None: ...

class AirportList(_message.Message):
    __slots__ = ("airport_list",)
    AIRPORT_LIST_FIELD_NUMBER: _ClassVar[int]
    airport_list: _containers.RepeatedCompositeFieldContainer[Airport]
    def __init__(self, airport_list: _Optional[_Iterable[_Union[Airport, _Mapping]]] = ...) -> None: ...

class AssignAirportsConfirmation(_message.Message):
    __slots__ = ("akn",)
    AKN_FIELD_NUMBER: _ClassVar[int]
    akn: str
    def __init__(self, akn: _Optional[str] = ...) -> None: ...
