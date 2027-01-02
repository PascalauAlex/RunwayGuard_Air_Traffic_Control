import queue
import threading
from dataclasses import dataclass, field

from models.MembershipChange import MembershipChange, MembershipEventType
from models.Node import Node
from models.NodeStatusEnum import NodeStatusEnum


@dataclass
class Registry:
    """Membership of the cluster: which towers exist, their status and the epoch.

    Thread safe: gRPC requests, the failure detector and the WatchMembership streams
    all use it from different threads, so every access goes through `_lock`.

    Epoch rule: it grows by 1 whenever the set of members changes (JOINED, DEAD).
    SUSPECT and RECOVERED do not change it, because the ring stays the same.
    """
    node_registry: dict[str, Node] = field(default_factory=dict)
    epoch: int = 0
    _lock: threading.RLock = field(default_factory=threading.RLock, repr=False, compare=False)
    _subscribers: list[queue.Queue] = field(default_factory=list, repr=False, compare=False)

    # ------------------------------------------------------------------ queries

    def check_node(self, node_id: str) -> bool:
        with self._lock:
            return node_id in self.node_registry

    def get_node(self, node_id: str) -> Node | None:
        """ Returns a Node object or None if the node with node_id is not in the registry """
        with self._lock:
            return self.node_registry.get(node_id, None)

    def get_node_status(self, node_id: str) -> NodeStatusEnum | None:
        """Returns the node's status or None if node_id is not in the registry."""
        with self._lock:
            node = self.node_registry.get(node_id)
            return node.status if node else None

    def get_all_nodes(self) -> list[Node]:
        """Snapshot of all nodes; safe to iterate while other threads modify the registry."""
        with self._lock:
            return list(self.node_registry.values())

    def empty_node_registry(self) -> bool:
        with self._lock:
            return len(self.node_registry) < 1

    def get_all_alive_nodes(self) -> list[Node]:
        with self._lock:
            return [node for node in self.node_registry.values() if node.status == NodeStatusEnum.ALIVE]

    def get_members(self) -> tuple[list[Node], int]:
        """Nodes that are part of the ring (ALIVE and SUSPECT) and the current epoch."""
        with self._lock:
            members = [node for node in self.node_registry.values() if node.status != NodeStatusEnum.DEAD]
            return members, self.epoch

    # ------------------------------------------------------------------ low-level updates

    def add_node(self, node: Node):
        with self._lock:
            self.node_registry[node.node_id] = node

    def modify_node_status(self, node_id: str, new_status: NodeStatusEnum) -> None:
        if not isinstance(new_status, NodeStatusEnum):
            return
        with self._lock:
            node = self.node_registry.get(node_id)
            if node is None or node.status == new_status:
                return
            node.status = new_status

    # ------------------------------------------------------------------ membership protocol

    def register_node(self, node_id: str, address: str, now: float) -> int:
        """Register (or register again) a tower. Always a new epoch.

        A tower that registers again may have restarted and lost its runway state, so
        the gateway must recompute and resend the assignment: that happens on JOINED.
        """
        with self._lock:
            self.node_registry[node_id] = Node(node_id=node_id, address=address,
                                               status=NodeStatusEnum.ALIVE, last_heartbeat=now)
            self.epoch += 1
            self._publish(MembershipChange(MembershipEventType.JOINED, node_id, address, self.epoch))
            return self.epoch

    def heartbeat(self, node_id: str, now: float) -> bool:
        """Record a heartbeat. False if the node is unknown or DEAD: it must register again."""
        with self._lock:
            node = self.node_registry.get(node_id)
            if node is None or node.status == NodeStatusEnum.DEAD:
                return False
            node.last_heartbeat = now
            if node.status == NodeStatusEnum.SUSPECT:
                node.status = NodeStatusEnum.ALIVE
                self._publish(MembershipChange(MembershipEventType.RECOVERED, node.node_id,
                                               node.address, self.epoch))
            return True

    def check_failures(self, now: float, suspect_after: float, dead_after: float) -> list[MembershipChange]:
        """Failure detector pass: ALIVE -> SUSPECT -> DEAD by heartbeat age. Returns the changes."""
        changes = []
        with self._lock:
            for node in self.node_registry.values():
                if node.status == NodeStatusEnum.DEAD:
                    continue
                age = now - node.last_heartbeat
                age_ms = int(age * 1000)
                if age > dead_after:
                    node.status = NodeStatusEnum.DEAD
                    self.epoch += 1
                    change = MembershipChange(MembershipEventType.DEAD, node.node_id, node.address,
                                              self.epoch, age_ms)
                elif age > suspect_after and node.status == NodeStatusEnum.ALIVE:
                    node.status = NodeStatusEnum.SUSPECT
                    change = MembershipChange(MembershipEventType.SUSPECT, node.node_id, node.address,
                                              self.epoch, age_ms)
                else:
                    continue
                self._publish(change)
                changes.append(change)
        return changes

    # ------------------------------------------------------------------ subscriptions (WatchMembership)

    def subscribe(self, now: float) -> tuple[queue.Queue, list[MembershipChange]]:
        """Returns (queue of future changes, snapshot of the current members).

        Both are taken under the same lock, so no change can fall between the snapshot
        and the subscription.
        """
        with self._lock:
            subscriber: queue.Queue = queue.Queue()
            self._subscribers.append(subscriber)
            snapshot = []
            for node in self.node_registry.values():
                if node.status == NodeStatusEnum.DEAD:
                    continue
                event = MembershipEventType.ALIVE if node.status == NodeStatusEnum.ALIVE else MembershipEventType.SUSPECT
                snapshot.append(MembershipChange(event, node.node_id, node.address, self.epoch,
                                                 int((now - node.last_heartbeat) * 1000)))
            snapshot.append(MembershipChange(MembershipEventType.SNAPSHOT_END, "", "", self.epoch))
            return subscriber, snapshot

    def unsubscribe(self, subscriber: queue.Queue) -> None:
        with self._lock:
            if subscriber in self._subscribers:
                self._subscribers.remove(subscriber)

    def _publish(self, change: MembershipChange) -> None:
        """Must be called with _lock held, so every subscriber sees changes in the same order."""
        for subscriber in self._subscribers:
            subscriber.put(change)
