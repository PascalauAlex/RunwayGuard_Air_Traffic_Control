import asyncio
import logging

from grpc import aio

from config import GatewayConfig
from models.node import Node
from proto.membership_proto import membership_pb2, membership_pb2_grpc
from services.assign_airports_service import AssignAirportsService
from services.cluster_state import ClusterState

logger = logging.getLogger("gateway.membership")


async def watch_membership(state: ClusterState, assigner: AssignAirportsService, config: GatewayConfig) -> None:
    """Background task for the whole life of the gateway.

    Opens WatchMembership, builds the membership from the snapshot (until SNAPSHOT_END),
    then applies every change. After each ring change it pushes the new assignment to
    the towers. If the registry is unreachable it keeps the last known state (requests
    are still routed) and reconnects; the new snapshot replaces the old state.
    """
    while True:
        try:
            async with aio.insecure_channel(config.membership_address) as channel:
                stub = membership_pb2_grpc.MembershipServiceStub(channel)
                stream = stub.WatchMembership(membership_pb2.NodeRequest(request="gateway"))
                snapshot: list[Node] = []
                in_snapshot = True
                async for event in stream:
                    if in_snapshot:
                        if event.event == membership_pb2.SNAPSHOT_END:
                            in_snapshot = False
                            moved = state.apply_snapshot(snapshot, event.epoch)
                            logger.info("MEMBERSHIP_SYNCED     epoch=%s members=%s owners=%s",
                                        state.epoch, sorted(state.members), state.owners)
                            if moved:
                                await assigner.push_assignments()
                        elif event.event in (membership_pb2.NODE_ALIVE, membership_pb2.NODE_SUSPECT):
                            snapshot.append(Node(
                                node_id=event.node.node_id, address=event.node.address,
                                status="ALIVE" if event.event == membership_pb2.NODE_ALIVE else "SUSPECT"))
                        continue
                    await _handle_event(state, assigner, event)
        except aio.AioRpcError as err:
            logger.warning("REGISTRY_UNREACHABLE  code=%s retry_in=%.1fs", err.code().name, config.reconnect_delay)
        await asyncio.sleep(config.reconnect_delay)


async def _handle_event(state: ClusterState, assigner: AssignAirportsService,
                        event: membership_pb2.MembershipEvent) -> None:
    node_id, address = event.node.node_id, event.node.address
    name = membership_pb2.EventType.Name(event.event)

    if event.event == membership_pb2.NODE_JOINED:
        # The tower may have restarted on the same address: open a fresh channel to it.
        await assigner.towers.reset(address)
        moved = state.node_joined(node_id, address, event.epoch)
    elif event.event == membership_pb2.NODE_DEAD:
        moved = state.node_dead(node_id, event.epoch)
    elif event.event == membership_pb2.NODE_SUSPECT:
        state.node_suspect(node_id)
        logger.warning("%-21s node=%s last_heartbeat=%sms ago -> its airports answer 503",
                       name, node_id, event.last_heartbeat_age_ms)
        return
    elif event.event == membership_pb2.NODE_RECOVERED:
        state.node_recovered(node_id)
        logger.info("%-21s node=%s", name, node_id)
        return
    else:
        return

    logger.info("RING_CHANGED          %s node=%s epoch=%s moved=%s (%s of %s airports) owners=%s",
                name, node_id, state.epoch, moved, len(moved), len(state.airports), state.owners)
    # Always resend after JOINED/DEAD: a tower that registered again may have restarted
    # and lost its airports, even when no airport changed owner.
    await assigner.push_assignments()
