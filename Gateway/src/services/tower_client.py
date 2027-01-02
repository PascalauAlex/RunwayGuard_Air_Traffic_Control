from grpc import aio

from proto.tower_proto import tower_service_pb2_grpc


# After a tower dies, gRPC waits longer and longer between reconnect attempts (up to
# 2 minutes by default). Keep the wait short, so a restarted tower is reachable at once.
_CHANNEL_OPTIONS = [
    ("grpc.initial_reconnect_backoff_ms", 200),
    ("grpc.min_reconnect_backoff_ms", 200),
    ("grpc.max_reconnect_backoff_ms", 1000),
]


class TowerClients:
    """One gRPC channel per tower address, reused for every call.

    When a tower joins again, `reset` drops its old channel and the next call opens a
    fresh one, instead of waiting for the old channel's reconnect backoff.
    """

    def __init__(self, timeout: float):
        self.timeout = timeout
        self._channels: dict[str, aio.Channel] = {}
        self._stubs: dict[str, tower_service_pb2_grpc.TowerServiceStub] = {}

    def stub(self, address: str) -> tower_service_pb2_grpc.TowerServiceStub:
        if address not in self._stubs:
            channel = aio.insecure_channel(address, options=_CHANNEL_OPTIONS)
            self._channels[address] = channel
            self._stubs[address] = tower_service_pb2_grpc.TowerServiceStub(channel)
        return self._stubs[address]

    async def reset(self, address: str) -> None:
        channel = self._channels.pop(address, None)
        self._stubs.pop(address, None)
        if channel is not None:
            await channel.close()

    async def close(self) -> None:
        for channel in self._channels.values():
            await channel.close()
        self._channels.clear()
        self._stubs.clear()
