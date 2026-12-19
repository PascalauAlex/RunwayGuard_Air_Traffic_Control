import pytest
from models.Node import Node
from models.Registry import Registry
from models.NodeStatusEnum import NodeStatusEnum



@pytest.fixture
def create_populated_node() -> Node:
    return Node(node_id="node_1",address="localhost:8000",status=NodeStatusEnum.ALIVE,last_heartbeat=0)

@pytest.fixture
def create_registry() -> Registry:
    return Registry()

@pytest.fixture
def create_populated_registry(create_registry : Registry, create_populated_node) -> Registry:
    registry = create_registry
    node = create_populated_node
    registry.node_registry[node.node_id] = node
    return registry