from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class EventType(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    NODE_JOINED: _ClassVar[EventType]
    NODE_SUSPECT: _ClassVar[EventType]
    NODE_RECOVERED: _ClassVar[EventType]
    NODE_DEAD: _ClassVar[EventType]
    NODE_ALIVE: _ClassVar[EventType]
NODE_JOINED: EventType
NODE_SUSPECT: EventType
NODE_RECOVERED: EventType
NODE_DEAD: EventType
NODE_ALIVE: EventType

class NodeRequest(_message.Message):
    __slots__ = ("request",)
    REQUEST_FIELD_NUMBER: _ClassVar[int]
    request: str
    def __init__(self, request: _Optional[str] = ...) -> None: ...

class Node(_message.Message):
    __slots__ = ("node_id", "address")
    NODE_ID_FIELD_NUMBER: _ClassVar[int]
    ADDRESS_FIELD_NUMBER: _ClassVar[int]
    node_id: str
    address: str
    def __init__(self, node_id: _Optional[str] = ..., address: _Optional[str] = ...) -> None: ...

class NodeList(_message.Message):
    __slots__ = ("node_list",)
    NODE_LIST_FIELD_NUMBER: _ClassVar[int]
    node_list: _containers.RepeatedCompositeFieldContainer[Node]
    def __init__(self, node_list: _Optional[_Iterable[_Union[Node, _Mapping]]] = ...) -> None: ...

class MembershipEvent(_message.Message):
    __slots__ = ("node", "event", "epoch", "last_hearth_beat_ms")
    NODE_FIELD_NUMBER: _ClassVar[int]
    EVENT_FIELD_NUMBER: _ClassVar[int]
    EPOCH_FIELD_NUMBER: _ClassVar[int]
    LAST_HEARTH_BEAT_MS_FIELD_NUMBER: _ClassVar[int]
    node: Node
    event: EventType
    epoch: int
    last_hearth_beat_ms: str
    def __init__(self, node: _Optional[_Union[Node, _Mapping]] = ..., event: _Optional[_Union[EventType, str]] = ..., epoch: _Optional[int] = ..., last_hearth_beat_ms: _Optional[str] = ...) -> None: ...
