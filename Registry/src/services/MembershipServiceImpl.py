import logging
import queue
from time import monotonic

from models.MembershipChange import MembershipChange, MembershipEventType
from models.Registry import Registry
from proto.membership_proto import membership_pb2, membership_pb2_grpc

logger = logging.getLogger("registry.membership")

_EVENT_TO_PB = {
    MembershipEventType.JOINED: membership_pb2.NODE_JOINED,
    MembershipEventType.SUSPECT: membership_pb2.NODE_SUSPECT,
    MembershipEventType.RECOVERED: membership_pb2.NODE_RECOVERED,
    MembershipEventType.DEAD: membership_pb2.NODE_DEAD,
    MembershipEventType.ALIVE: membership_pb2.NODE_ALIVE,
    MembershipEventType.SNAPSHOT_END: membership_pb2.SNAPSHOT_END,
}


def _to_pb(change: MembershipChange) -> membership_pb2.MembershipEvent:
    return membership_pb2.MembershipEvent(
        node=membership_pb2.Node(node_id=change.node_id, address=change.address),
        event=_EVENT_TO_PB[change.event],
        epoch=change.epoch,
        last_heartbeat_age_ms=change.last_heartbeat_age_ms,
    )


class MembershipServiceImpl(membership_pb2_grpc.MembershipServiceServicer):
    """MembershipService (server: Registry, client: Gateway)."""

    def __init__(self, registry: Registry, poll_interval: float = 0.5):
        self.registry = registry
        self.poll_interval = poll_interval

    def ListNodes(self, request, context):
        members, epoch = self.registry.get_members()
        return membership_pb2.NodeList(
            node_list=[membership_pb2.Node(node_id=node.node_id, address=node.address) for node in members],
            epoch=epoch,
        )

    def WatchMembership(self, request, context):
        """Snapshot first (every member + SNAPSHOT_END), then every change, until the client leaves."""
        subscriber, snapshot = self.registry.subscribe(monotonic())
        logger.info("WATCH_STARTED         client=%s members=%s", request.request or "?", len(snapshot) - 1)
        try:
            for change in snapshot:
                yield _to_pb(change)
            while context.is_active():
                try:
                    change = subscriber.get(timeout=self.poll_interval)
                except queue.Empty:
                    continue  # re-check whether the client is still connected
                yield _to_pb(change)
        finally:
            self.registry.unsubscribe(subscriber)
            logger.info("WATCH_ENDED           client=%s", request.request or "?")
