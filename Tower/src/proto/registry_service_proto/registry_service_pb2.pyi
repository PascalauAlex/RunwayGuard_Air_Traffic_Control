from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class Status(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    ALIVE: _ClassVar[Status]
ALIVE: Status

class TowerInfo(_message.Message):
    __slots__ = ("node_id", "address")
    NODE_ID_FIELD_NUMBER: _ClassVar[int]
    ADDRESS_FIELD_NUMBER: _ClassVar[int]
    node_id: str
    address: str
    def __init__(self, node_id: _Optional[str] = ..., address: _Optional[str] = ...) -> None: ...

class Epoch(_message.Message):
    __slots__ = ("epoch_number",)
    EPOCH_NUMBER_FIELD_NUMBER: _ClassVar[int]
    epoch_number: int
    def __init__(self, epoch_number: _Optional[int] = ...) -> None: ...

class HearthBeatRequest(_message.Message):
    __slots__ = ("node_id", "address", "status")
    NODE_ID_FIELD_NUMBER: _ClassVar[int]
    ADDRESS_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    node_id: str
    address: str
    status: Status
    def __init__(self, node_id: _Optional[str] = ..., address: _Optional[str] = ..., status: _Optional[_Union[Status, str]] = ...) -> None: ...

class HearthBeatResponse(_message.Message):
    __slots__ = ("akn",)
    AKN_FIELD_NUMBER: _ClassVar[int]
    akn: str
    def __init__(self, akn: _Optional[str] = ...) -> None: ...
