import queue

from models.MembershipChange import MembershipEventType
from models.NodeStatusEnum import NodeStatusEnum
from models.Registry import Registry

SUSPECT_AFTER = 2.0
DEAD_AFTER = 4.0


def check(registry: Registry, now: float):
    return registry.check_failures(now, SUSPECT_AFTER, DEAD_AFTER)


def drain(subscriber: queue.Queue) -> list:
    events = []
    while not subscriber.empty():
        events.append(subscriber.get_nowait())
    return events


def test_register_creates_alive_node_and_new_epoch():
    registry = Registry()
    assert registry.register_node("tower-1", "localhost:50061", now=0.0) == 1
    assert registry.register_node("tower-2", "localhost:50062", now=0.0) == 2
    assert registry.get_node_status("tower-1") == NodeStatusEnum.ALIVE


def test_heartbeat_from_unknown_node_is_rejected():
    assert Registry().heartbeat("ghost", now=0.0) is False


def test_silent_node_becomes_suspect_then_dead():
    registry = Registry()
    registry.register_node("tower-1", "localhost:50061", now=0.0)

    assert check(registry, 1.9) == []
    suspect = check(registry, 2.1)
    assert [c.event for c in suspect] == [MembershipEventType.SUSPECT]
    assert registry.epoch == 1                      # SUSPECT does not change the ring

    dead = check(registry, 4.1)
    assert [c.event for c in dead] == [MembershipEventType.DEAD]
    assert registry.get_node_status("tower-1") == NodeStatusEnum.DEAD
    assert registry.epoch == 2                      # DEAD does


def test_heartbeat_while_suspect_recovers_without_new_epoch():
    registry = Registry()
    registry.register_node("tower-1", "localhost:50061", now=0.0)
    check(registry, 2.5)
    assert registry.heartbeat("tower-1", now=2.6) is True
    assert registry.get_node_status("tower-1") == NodeStatusEnum.ALIVE
    assert registry.epoch == 1
    assert check(registry, 4.5) == []               # age is measured from the last heartbeat


def test_dead_node_must_register_again():
    registry = Registry()
    registry.register_node("tower-1", "localhost:50061", now=0.0)
    check(registry, 5.0)
    assert registry.heartbeat("tower-1", now=5.1) is False
    assert registry.register_node("tower-1", "localhost:50061", now=5.2) == 3
    assert registry.get_node_status("tower-1") == NodeStatusEnum.ALIVE


def test_members_exclude_dead_nodes():
    registry = Registry()
    registry.register_node("tower-1", "a", now=0.0)
    registry.register_node("tower-2", "b", now=3.0)
    check(registry, 5.0)                            # tower-1 DEAD, tower-2 still fine
    members, epoch = registry.get_members()
    assert [n.node_id for n in members] == ["tower-2"]
    assert epoch == 3


def test_subscription_gets_snapshot_then_changes_in_order():
    registry = Registry()
    registry.register_node("tower-1", "a", now=0.0)
    registry.register_node("tower-2", "b", now=0.0)

    subscriber, snapshot = registry.subscribe(now=0.5)
    assert [(c.event, c.node_id) for c in snapshot] == [
        (MembershipEventType.ALIVE, "tower-1"),
        (MembershipEventType.ALIVE, "tower-2"),
        (MembershipEventType.SNAPSHOT_END, ""),
    ]

    registry.heartbeat("tower-2", now=3.0)
    check(registry, 2.5)          # tower-1 SUSPECT
    check(registry, 4.5)          # tower-1 DEAD
    registry.register_node("tower-3", "c", now=5.0)

    events = [(c.event, c.node_id, c.epoch) for c in drain(subscriber)]
    assert events == [
        (MembershipEventType.SUSPECT, "tower-1", 2),
        (MembershipEventType.DEAD, "tower-1", 3),
        (MembershipEventType.JOINED, "tower-3", 4),
    ]

    registry.unsubscribe(subscriber)
    registry.register_node("tower-4", "d", now=6.0)
    assert subscriber.empty()
