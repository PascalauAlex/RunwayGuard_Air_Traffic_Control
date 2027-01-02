import threading

from models.clearancetype import ClearanceType
from models.results import ClearanceStatus, RunwayActionStatus
from models.runwaystatus import RunwayStatus
from models.token import Token

TAKEOFF = ClearanceType.TAKEOFF


# ---------------------------------------------------------------- Token

def test_token_is_ordered_by_epoch_then_counter():
    assert Token(3, 1) > Token(2, 9)
    assert Token(2, 4) > Token(2, 3)
    assert Token(2, 3) == Token(2, 3)


# ---------------------------------------------------------------- RequestClearance

def test_two_requests_on_same_runway_one_granted_one_denied(manager):
    first = manager.request_clearance("LRCL", "07/25", "ROT123", TAKEOFF)
    second = manager.request_clearance("LRCL", "07/25", "WZZ456", TAKEOFF)

    assert first.status == ClearanceStatus.GRANTED
    assert first.token == Token(2, 1)
    assert first.lease_remaining_ms == 10_000
    assert second.status == ClearanceStatus.DENIED
    assert second.holder == "ROT123"
    assert second.token is None


def test_different_runways_are_independent(manager):
    a = manager.request_clearance("LROP", "08R/26L", "ROT1", TAKEOFF)
    b = manager.request_clearance("LROP", "08L/26R", "ROT2", TAKEOFF)
    assert a.status == b.status == ClearanceStatus.GRANTED


def test_same_callsign_asking_again_keeps_its_token(manager):
    first = manager.request_clearance("LRCL", "07/25", "ROT123", TAKEOFF)
    again = manager.request_clearance("LRCL", "07/25", "ROT123", TAKEOFF)
    assert again.status == ClearanceStatus.GRANTED
    assert again.token == first.token


def test_not_owner_and_unknown_runway(manager):
    assert manager.request_clearance("LRTR", "11/29", "ROT1", TAKEOFF).status == ClearanceStatus.NOT_OWNER
    assert manager.request_clearance("LRCL", "99/27", "ROT1", TAKEOFF).status == ClearanceStatus.UNKNOWN_RUNWAY


# ---------------------------------------------------------------- Lease

def test_lease_expires_after_10_seconds_without_release(manager, clock):
    manager.request_clearance("LRCL", "07/25", "ROT123", TAKEOFF)

    clock.advance(9.9)
    assert manager.expire_leases() == 0
    clock.advance(0.2)
    assert manager.expire_leases() == 1

    runway = manager.tower.airports["LRCL"].runways["07/25"]
    assert runway.status == RunwayStatus.FREE
    assert runway.holder is None

    nxt = manager.request_clearance("LRCL", "07/25", "WZZ456", TAKEOFF)
    assert nxt.status == ClearanceStatus.GRANTED
    assert nxt.token == Token(2, 2)


def test_expired_lease_is_not_active_even_before_the_expiry_thread_runs(manager, clock):
    granted = manager.request_clearance("LRCL", "07/25", "ROT123", TAKEOFF)
    clock.advance(10.1)
    # expire_leases() was NOT called: the operation itself must see that the lease is over.
    result = manager.enter_runway("LRCL", "07/25", "ROT123", granted.token)
    assert result.status == RunwayActionStatus.NO_ACTIVE_CLEARANCE


def test_enter_renews_lease_and_release_frees_runway(manager, clock):
    granted = manager.request_clearance("LRCL", "07/25", "ROT123", TAKEOFF)
    clock.advance(8)
    entered = manager.enter_runway("LRCL", "07/25", "ROT123", granted.token)
    assert entered.status == RunwayActionStatus.OK
    assert entered.lease_remaining_ms == 10_000

    clock.advance(8)  # 16 s after the grant, still active thanks to the renewal
    assert manager.tower.airports["LRCL"].runways["07/25"].status == RunwayStatus.ON_RUNWAY
    assert manager.expire_leases() == 0

    released = manager.release_runway("LRCL", "07/25", "ROT123", granted.token)
    assert released.status == RunwayActionStatus.OK
    assert manager.tower.airports["LRCL"].runways["07/25"].status == RunwayStatus.FREE


# ---------------------------------------------------------------- Fencing

def test_zombie_with_old_token_is_rejected(manager, clock):
    zombie = manager.request_clearance("LRCL", "07/25", "ROT123", TAKEOFF)      # T 2.1
    clock.advance(10.5)                                                          # lease expires
    winner = manager.request_clearance("LRCL", "07/25", "WZZ456", TAKEOFF)      # T 2.2
    assert winner.token > zombie.token

    late = manager.enter_runway("LRCL", "07/25", "ROT123", zombie.token)
    assert late.status == RunwayActionStatus.STALE_TOKEN
    assert late.current_token == winner.token
    assert late.holder == "WZZ456"

    # The zombie cannot release the runway it no longer owns either.
    assert manager.release_runway("LRCL", "07/25", "ROT123", zombie.token).status == RunwayActionStatus.STALE_TOKEN
    assert manager.tower.airports["LRCL"].runways["07/25"].holder == "WZZ456"


def test_other_callsign_with_current_token_is_not_holder(manager):
    granted = manager.request_clearance("LRCL", "07/25", "ROT123", TAKEOFF)
    result = manager.enter_runway("LRCL", "07/25", "WZZ456", granted.token)
    assert result.status == RunwayActionStatus.NOT_HOLDER


def test_token_from_the_future_is_invalid(manager):
    manager.request_clearance("LRCL", "07/25", "ROT123", TAKEOFF)
    result = manager.enter_runway("LRCL", "07/25", "ROT123", Token(2, 99))
    assert result.status == RunwayActionStatus.INVALID_TOKEN


# ---------------------------------------------------------------- AssignAirports

def test_assign_keeps_resets_and_removes_airports(manager, make_airport):
    granted = manager.request_clearance("LRCL", "07/25", "ROT123", TAKEOFF)

    # Epoch 3: keep LRCL, lose LROP, gain LRSB.
    assert manager.assign_airports(3, [make_airport("LRCL", "07/25"), make_airport("LRSB", "09/27")])

    assert manager.tower.epoch == 3
    assert set(manager.tower.airports) == {"LRCL", "LRSB"}
    lrcl = manager.tower.airports["LRCL"].runways["07/25"]
    assert lrcl.holder == "ROT123" and lrcl.token == granted.token          # kept with its state
    assert manager.tower.airports["LRSB"].runways["09/27"].status == RunwayStatus.FREE
    assert manager.request_clearance("LROP", "08R/26L", "X", TAKEOFF).status == ClearanceStatus.NOT_OWNER


def test_new_epoch_gives_bigger_tokens_even_when_counter_restarts(manager, make_airport):
    old = manager.request_clearance("LROP", "08R/26L", "ROT1", TAKEOFF)       # T 2.1 on this tower
    # LROP moves away and later comes back at epoch 4: state reset, counter restarts.
    manager.assign_airports(3, [make_airport("LRCL", "07/25")])
    manager.assign_airports(4, [make_airport("LRCL", "07/25"), make_airport("LROP", "08R/26L", "08L/26R")])
    new = manager.request_clearance("LROP", "08R/26L", "ROT2", TAKEOFF)
    assert new.token == Token(4, 1)
    assert new.token > old.token


def test_assign_with_older_epoch_is_ignored(manager, make_airport):
    assert manager.assign_airports(1, [make_airport("LRTR", "11/29")]) is False
    assert manager.tower.epoch == 2
    assert "LRTR" not in manager.tower.airports


# ---------------------------------------------------------------- Concurrency

def test_20_simultaneous_requests_exactly_one_granted(manager):
    barrier = threading.Barrier(20)
    results = []
    results_lock = threading.Lock()

    def request(i: int) -> None:
        barrier.wait()  # release all 20 threads at the same moment
        result = manager.request_clearance("LRCL", "07/25", f"FLT{i:03d}", TAKEOFF)
        with results_lock:
            results.append(result)

    threads = [threading.Thread(target=request, args=(i,)) for i in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    granted = [r for r in results if r.status == ClearanceStatus.GRANTED]
    denied = [r for r in results if r.status == ClearanceStatus.DENIED]
    assert len(granted) == 1
    assert len(denied) == 19
    assert all(r.holder == granted[0].holder for r in denied)
