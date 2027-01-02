from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class ClearanceType(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    CLEARANCE_TYPE_UNSPECIFIED: _ClassVar[ClearanceType]
    TAKEOFF: _ClassVar[ClearanceType]
    LANDING: _ClassVar[ClearanceType]

class ClearanceStatus(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    CLEARANCE_STATUS_UNSPECIFIED: _ClassVar[ClearanceStatus]
    CLEARANCE_GRANTED: _ClassVar[ClearanceStatus]
    CLEARANCE_DENIED: _ClassVar[ClearanceStatus]
    CLEARANCE_NOT_OWNER: _ClassVar[ClearanceStatus]
    CLEARANCE_UNKNOWN_RUNWAY: _ClassVar[ClearanceStatus]

class RunwayActionStatus(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    RUNWAY_ACTION_STATUS_UNSPECIFIED: _ClassVar[RunwayActionStatus]
    ACTION_OK: _ClassVar[RunwayActionStatus]
    ACTION_STALE_TOKEN: _ClassVar[RunwayActionStatus]
    ACTION_INVALID_TOKEN: _ClassVar[RunwayActionStatus]
    ACTION_NOT_HOLDER: _ClassVar[RunwayActionStatus]
    ACTION_NO_ACTIVE_CLEARANCE: _ClassVar[RunwayActionStatus]
    ACTION_NOT_OWNER: _ClassVar[RunwayActionStatus]
    ACTION_UNKNOWN_RUNWAY: _ClassVar[RunwayActionStatus]

class RunwayStatus(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    RUNWAY_STATUS_UNSPECIFIED: _ClassVar[RunwayStatus]
    RUNWAY_FREE: _ClassVar[RunwayStatus]
    RUNWAY_CLEARED: _ClassVar[RunwayStatus]
    RUNWAY_ON_RUNWAY: _ClassVar[RunwayStatus]
CLEARANCE_TYPE_UNSPECIFIED: ClearanceType
TAKEOFF: ClearanceType
LANDING: ClearanceType
CLEARANCE_STATUS_UNSPECIFIED: ClearanceStatus
CLEARANCE_GRANTED: ClearanceStatus
CLEARANCE_DENIED: ClearanceStatus
CLEARANCE_NOT_OWNER: ClearanceStatus
CLEARANCE_UNKNOWN_RUNWAY: ClearanceStatus
RUNWAY_ACTION_STATUS_UNSPECIFIED: RunwayActionStatus
ACTION_OK: RunwayActionStatus
ACTION_STALE_TOKEN: RunwayActionStatus
ACTION_INVALID_TOKEN: RunwayActionStatus
ACTION_NOT_HOLDER: RunwayActionStatus
ACTION_NO_ACTIVE_CLEARANCE: RunwayActionStatus
ACTION_NOT_OWNER: RunwayActionStatus
ACTION_UNKNOWN_RUNWAY: RunwayActionStatus
RUNWAY_STATUS_UNSPECIFIED: RunwayStatus
RUNWAY_FREE: RunwayStatus
RUNWAY_CLEARED: RunwayStatus
RUNWAY_ON_RUNWAY: RunwayStatus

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

class AssignAirportsRequest(_message.Message):
    __slots__ = ("epoch", "node_id", "airports")
    EPOCH_FIELD_NUMBER: _ClassVar[int]
    NODE_ID_FIELD_NUMBER: _ClassVar[int]
    AIRPORTS_FIELD_NUMBER: _ClassVar[int]
    epoch: int
    node_id: str
    airports: _containers.RepeatedCompositeFieldContainer[Airport]
    def __init__(self, epoch: _Optional[int] = ..., node_id: _Optional[str] = ..., airports: _Optional[_Iterable[_Union[Airport, _Mapping]]] = ...) -> None: ...

class AssignAirportsResponse(_message.Message):
    __slots__ = ("applied", "current_epoch")
    APPLIED_FIELD_NUMBER: _ClassVar[int]
    CURRENT_EPOCH_FIELD_NUMBER: _ClassVar[int]
    applied: bool
    current_epoch: int
    def __init__(self, applied: _Optional[bool] = ..., current_epoch: _Optional[int] = ...) -> None: ...

class Token(_message.Message):
    __slots__ = ("epoch", "counter")
    EPOCH_FIELD_NUMBER: _ClassVar[int]
    COUNTER_FIELD_NUMBER: _ClassVar[int]
    epoch: int
    counter: int
    def __init__(self, epoch: _Optional[int] = ..., counter: _Optional[int] = ...) -> None: ...

class ClearanceRequest(_message.Message):
    __slots__ = ("airport", "runway", "callsign", "type")
    AIRPORT_FIELD_NUMBER: _ClassVar[int]
    RUNWAY_FIELD_NUMBER: _ClassVar[int]
    CALLSIGN_FIELD_NUMBER: _ClassVar[int]
    TYPE_FIELD_NUMBER: _ClassVar[int]
    airport: str
    runway: str
    callsign: str
    type: ClearanceType
    def __init__(self, airport: _Optional[str] = ..., runway: _Optional[str] = ..., callsign: _Optional[str] = ..., type: _Optional[_Union[ClearanceType, str]] = ...) -> None: ...

class ClearanceResponse(_message.Message):
    __slots__ = ("status", "token", "holder", "lease_remaining_ms", "reason", "node_id", "epoch")
    STATUS_FIELD_NUMBER: _ClassVar[int]
    TOKEN_FIELD_NUMBER: _ClassVar[int]
    HOLDER_FIELD_NUMBER: _ClassVar[int]
    LEASE_REMAINING_MS_FIELD_NUMBER: _ClassVar[int]
    REASON_FIELD_NUMBER: _ClassVar[int]
    NODE_ID_FIELD_NUMBER: _ClassVar[int]
    EPOCH_FIELD_NUMBER: _ClassVar[int]
    status: ClearanceStatus
    token: Token
    holder: str
    lease_remaining_ms: int
    reason: str
    node_id: str
    epoch: int
    def __init__(self, status: _Optional[_Union[ClearanceStatus, str]] = ..., token: _Optional[_Union[Token, _Mapping]] = ..., holder: _Optional[str] = ..., lease_remaining_ms: _Optional[int] = ..., reason: _Optional[str] = ..., node_id: _Optional[str] = ..., epoch: _Optional[int] = ...) -> None: ...

class RunwayActionRequest(_message.Message):
    __slots__ = ("airport", "runway", "callsign", "token")
    AIRPORT_FIELD_NUMBER: _ClassVar[int]
    RUNWAY_FIELD_NUMBER: _ClassVar[int]
    CALLSIGN_FIELD_NUMBER: _ClassVar[int]
    TOKEN_FIELD_NUMBER: _ClassVar[int]
    airport: str
    runway: str
    callsign: str
    token: Token
    def __init__(self, airport: _Optional[str] = ..., runway: _Optional[str] = ..., callsign: _Optional[str] = ..., token: _Optional[_Union[Token, _Mapping]] = ...) -> None: ...

class RunwayActionResponse(_message.Message):
    __slots__ = ("status", "current_token", "holder", "lease_remaining_ms", "node_id", "epoch")
    STATUS_FIELD_NUMBER: _ClassVar[int]
    CURRENT_TOKEN_FIELD_NUMBER: _ClassVar[int]
    HOLDER_FIELD_NUMBER: _ClassVar[int]
    LEASE_REMAINING_MS_FIELD_NUMBER: _ClassVar[int]
    NODE_ID_FIELD_NUMBER: _ClassVar[int]
    EPOCH_FIELD_NUMBER: _ClassVar[int]
    status: RunwayActionStatus
    current_token: Token
    holder: str
    lease_remaining_ms: int
    node_id: str
    epoch: int
    def __init__(self, status: _Optional[_Union[RunwayActionStatus, str]] = ..., current_token: _Optional[_Union[Token, _Mapping]] = ..., holder: _Optional[str] = ..., lease_remaining_ms: _Optional[int] = ..., node_id: _Optional[str] = ..., epoch: _Optional[int] = ...) -> None: ...

class GetRunwaysRequest(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class RunwayState(_message.Message):
    __slots__ = ("airport", "runway", "status", "holder", "token", "lease_remaining_ms")
    AIRPORT_FIELD_NUMBER: _ClassVar[int]
    RUNWAY_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    HOLDER_FIELD_NUMBER: _ClassVar[int]
    TOKEN_FIELD_NUMBER: _ClassVar[int]
    LEASE_REMAINING_MS_FIELD_NUMBER: _ClassVar[int]
    airport: str
    runway: str
    status: RunwayStatus
    holder: str
    token: Token
    lease_remaining_ms: int
    def __init__(self, airport: _Optional[str] = ..., runway: _Optional[str] = ..., status: _Optional[_Union[RunwayStatus, str]] = ..., holder: _Optional[str] = ..., token: _Optional[_Union[Token, _Mapping]] = ..., lease_remaining_ms: _Optional[int] = ...) -> None: ...

class GetRunwaysResponse(_message.Message):
    __slots__ = ("node_id", "epoch", "runways")
    NODE_ID_FIELD_NUMBER: _ClassVar[int]
    EPOCH_FIELD_NUMBER: _ClassVar[int]
    RUNWAYS_FIELD_NUMBER: _ClassVar[int]
    node_id: str
    epoch: int
    runways: _containers.RepeatedCompositeFieldContainer[RunwayState]
    def __init__(self, node_id: _Optional[str] = ..., epoch: _Optional[int] = ..., runways: _Optional[_Iterable[_Union[RunwayState, _Mapping]]] = ...) -> None: ...
