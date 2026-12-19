import pytest
from models.Registry import Registry
from models.Node import Node
from models.NodeStatusEnum import NodeStatusEnum

class TestRegistryModel:


    def test_empty_registry_creation(self,create_registry):
        registry = create_registry
        assert registry.epoch == 0
        assert type(registry.node_registry) == dict
        assert len(registry.node_registry) == 0

    def test_registry_instantiation(self,create_populated_node : Node):
        registry = Registry()
        node = create_populated_node
        registry.node_registry[node.node_id] = node
        assert len(registry.node_registry) == 1
        node_registry = registry.node_registry
        assert node_registry[node.node_id].status == NodeStatusEnum.ALIVE
        assert node_registry[node.node_id].address == node.address
        assert node_registry[node.node_id].last_heartbeat == 0

    def test_check_node_registry(self, create_populated_registry : Registry):
        registry = create_populated_registry
        assert registry.check_node("node_1")
        assert not registry.check_node("node_99")

    def test_get_node(self,create_populated_registry : Registry):
        registry = create_populated_registry
        node = registry.get_node(node_id="node_1")
        assert type(node) == Node
        assert node.node_id == "node_1"
        assert node.last_heartbeat == 0
        assert node.status == NodeStatusEnum.ALIVE
        assert node.address == "localhost:8000"

        empty_response = registry.get_node(node_id="node_99")
        assert empty_response is None

    def test_get_node_status(self,create_populated_registry : Registry):
        registry = create_populated_registry
        node_status = registry.get_node_status("node_1")
        assert type(node_status) == NodeStatusEnum
        print(f"\nNode Status: {node_status}")
        assert registry.get_node_status("node_99") is None

    def test_modify_node_status(self, create_populated_registry : Registry):
        registry = create_populated_registry
        registry.modify_node_status("node_1",NodeStatusEnum.SUSPECT)
        assert registry.node_registry["node_1"].status == NodeStatusEnum.SUSPECT

        registry.modify_node_status("node_1",1)
        assert registry.node_registry["node_1"].status == NodeStatusEnum.SUSPECT

        registry.modify_node_status("node_1", "FAKE_STATUS")
        assert registry.node_registry["node_1"].status != "FAKE_STATUS"










