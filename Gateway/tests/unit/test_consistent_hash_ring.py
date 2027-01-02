from consistent_hashing import ConsistentHashRing

AIRPORTS = ["LRCL", "LROP", "LRTR", "LRIA", "LRSB"]
TOWERS = ["tower-1", "tower-2", "tower-3"]


def build(towers, count=16) -> ConsistentHashRing:
    ring = ConsistentHashRing(count)
    for tower in towers:
        ring.add_server(tower)
    return ring


class TestConsistentHashRing:

    def test_empty_ring_has_no_owner(self, create_hash_ring):
        assert create_hash_ring.get_server("LRCL") == ""

    def test_positions_are_stable_across_instances(self):
        # Every gateway (and every restart) must compute the same owners.
        assert [build(TOWERS).get_server(a) for a in AIRPORTS] == [build(TOWERS).get_server(a) for a in AIRPORTS]
        assert ConsistentHashRing.get_hash("LRCL") == ConsistentHashRing.get_hash("LRCL")

    def test_airports_are_spread_over_more_than_one_tower(self):
        owners = {build(TOWERS).get_server(a) for a in AIRPORTS}
        assert len(owners) >= 2

    def test_removing_a_tower_moves_only_its_airports(self):
        before = build(TOWERS)
        owners_before = {a: before.get_server(a) for a in AIRPORTS}
        for removed in TOWERS:
            after = build([t for t in TOWERS if t != removed])
            for airport in AIRPORTS:
                if owners_before[airport] != removed:
                    assert after.get_server(airport) == owners_before[airport]
                else:
                    assert after.get_server(airport) != removed

    def test_adding_a_tower_only_takes_airports_for_itself(self):
        before = build(TOWERS)
        after = build(TOWERS + ["tower-4"])
        for airport in AIRPORTS:
            assert after.get_server(airport) in (before.get_server(airport), "tower-4")

    def test_owner_is_first_virtual_node_clockwise(self):
        ring = build(TOWERS, count=4)
        for airport in AIRPORTS:
            position = ConsistentHashRing.get_hash(airport)
            candidates = [(p, v) for p, v in ring.ring if p >= position] or ring.ring[:1]
            assert ring.get_server(airport) == ring.node_map[candidates[0][1]]
