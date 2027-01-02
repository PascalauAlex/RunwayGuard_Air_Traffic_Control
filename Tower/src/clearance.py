import logging
import time
from collections.abc import Callable, Iterable

from models.airport import Airport
from models.clearancetype import ClearanceType
from models.results import (
    ClearanceResult,
    ClearanceStatus,
    RunwayActionResult,
    RunwayActionStatus,
)
from models.runway import Runway
from models.runwaystatus import RunwayStatus
from models.token import Token
from models.tower import Tower

logger = logging.getLogger("tower.clearance")

Clock = Callable[[], float]


class ClearanceManager:
    """Runway clearance logic for one tower: per-runway lock + lease + fencing token.

    Pure logic: no gRPC and no threads of its own. The clock is injected, so tests can
    move time forward without sleeping.

    Locking rules (one order only, so no deadlock):
      * tower.lock protects tower.epoch and the tower.airports dict.
      * runway.lock protects every field of one runway.
      * While holding a runway lock we may briefly take tower.lock (ownership re-check).
        We never take a runway lock while holding tower.lock.
      * No network calls and no sleeps while holding a lock.
    """

    def __init__(self, tower: Tower, clock: Clock = time.monotonic, lease_seconds: float = 10.0):
        self.tower = tower
        self.clock = clock
        self.lease_seconds = lease_seconds

    # ------------------------------------------------------------------ AssignAirports

    def assign_airports(self, epoch: int, airports: Iterable[Airport]) -> bool:
        """Replace the set of owned airports. Returns False if the epoch is older than ours.

        * airports we already own keep their runways and their state;
        * new airports start with every runway FREE (RUNWAY_STATE_RESET);
        * airports missing from the list are dropped (they belong to another tower now).
        """
        incoming = {airport.icao_code: airport for airport in airports}
        with self.tower.lock:
            current_epoch = self.tower.epoch
            if epoch < current_epoch:
                stale = True
            else:
                stale = False
                new_airports: dict[str, Airport] = {}
                added: list[Airport] = []
                for icao, airport in incoming.items():
                    existing = self.tower.airports.get(icao)
                    if existing is not None:
                        new_airports[icao] = existing
                    else:
                        fresh = Airport(
                            icao_code=airport.icao_code,
                            iata_code=airport.iata_code,
                            name=airport.name,
                            coordinates=airport.coordinates,
                            runways={name: Runway(name=name) for name in airport.runways},
                        )
                        new_airports[icao] = fresh
                        added.append(fresh)
                removed = [icao for icao in self.tower.airports if icao not in incoming]
                kept = [icao for icao in incoming if icao in self.tower.airports]
                self.tower.airports = new_airports
                self.tower.epoch = epoch

        if stale:
            self._log("ASSIGN_IGNORED", epoch=epoch, detail=f"older than current epoch {current_epoch}")
            return False

        for airport in added:
            self._log("RUNWAY_STATE_RESET", epoch=epoch, airport=airport.icao_code,
                      detail=f"runways={','.join(airport.runways) or '-'}")
        self._log("AIRPORTS_ASSIGNED", epoch=epoch,
                  detail=f"kept={kept} added={[a.icao_code for a in added]} removed={removed}")
        return True

    # ------------------------------------------------------------------ RequestClearance

    def request_clearance(self, icao: str, runway_name: str, callsign: str,
                          clearance_type: ClearanceType) -> ClearanceResult:
        airport, runway = self._lookup(icao, runway_name)
        if airport is None:
            self._log("NOT_OWNER", airport=icao, runway=runway_name, callsign=callsign)
            return ClearanceResult(ClearanceStatus.NOT_OWNER)
        if runway is None:
            self._log("UNKNOWN_RUNWAY", airport=icao, runway=runway_name, callsign=callsign)
            return ClearanceResult(ClearanceStatus.UNKNOWN_RUNWAY)

        with runway.lock:
            epoch = self._owner_epoch(icao, airport)
            if epoch is None:
                self._log("NOT_OWNER", airport=icao, runway=runway_name, callsign=callsign)
                return ClearanceResult(ClearanceStatus.NOT_OWNER)

            now = self.clock()
            self._expire_if_due(icao, runway, now)

            if runway.is_active(now):
                if runway.holder == callsign:
                    # Same aircraft asking again (e.g. a retry after a timeout):
                    # it keeps its clearance and its token, no new token is issued.
                    return ClearanceResult(ClearanceStatus.GRANTED, token=runway.token, holder=callsign,
                                           lease_remaining_ms=runway.lease_remaining_ms(now))
                self._log("CLEARANCE_DENIED", airport=icao, runway=runway_name, callsign=callsign,
                          detail=f"OCCUPIED by {runway.holder} ({runway.token})")
                return ClearanceResult(ClearanceStatus.DENIED, holder=runway.holder, reason="OCCUPIED")

            runway.counter += 1
            token = Token(epoch=epoch, counter=runway.counter)
            runway.status = RunwayStatus.CLEARED
            runway.holder = callsign
            runway.clearance_type = clearance_type
            runway.token = token
            runway.expires_at = now + self.lease_seconds
            self._log("CLEARANCE_GRANTED", airport=icao, runway=runway_name, callsign=callsign,
                      token=token, detail=clearance_type.name)
            return ClearanceResult(ClearanceStatus.GRANTED, token=token, holder=callsign,
                                   lease_remaining_ms=runway.lease_remaining_ms(now))

    # ------------------------------------------------------------------ EnterRunway / ReleaseRunway

    def enter_runway(self, icao: str, runway_name: str, callsign: str, token: Token) -> RunwayActionResult:
        """The aircraft is physically on the runway. Renews the lease."""
        return self._runway_action(icao, runway_name, callsign, token, enter=True)

    def release_runway(self, icao: str, runway_name: str, callsign: str, token: Token) -> RunwayActionResult:
        """Runway vacated. The runway becomes FREE."""
        return self._runway_action(icao, runway_name, callsign, token, enter=False)

    def _runway_action(self, icao: str, runway_name: str, callsign: str, token: Token,
                       enter: bool) -> RunwayActionResult:
        airport, runway = self._lookup(icao, runway_name)
        if airport is None:
            self._log("NOT_OWNER", airport=icao, runway=runway_name, callsign=callsign, token=token)
            return RunwayActionResult(RunwayActionStatus.NOT_OWNER)
        if runway is None:
            self._log("UNKNOWN_RUNWAY", airport=icao, runway=runway_name, callsign=callsign, token=token)
            return RunwayActionResult(RunwayActionStatus.UNKNOWN_RUNWAY)

        with runway.lock:
            if self._owner_epoch(icao, airport) is None:
                self._log("NOT_OWNER", airport=icao, runway=runway_name, callsign=callsign, token=token)
                return RunwayActionResult(RunwayActionStatus.NOT_OWNER)

            now = self.clock()
            self._expire_if_due(icao, runway, now)

            rejection = self._check_token(icao, runway, callsign, token, now)
            if rejection is not None:
                return rejection

            if enter:
                runway.status = RunwayStatus.ON_RUNWAY
                runway.expires_at = now + self.lease_seconds
                self._log("RUNWAY_ENTERED", airport=icao, runway=runway_name, callsign=callsign, token=token)
                return RunwayActionResult(RunwayActionStatus.OK, current_token=runway.token,
                                          holder=callsign, lease_remaining_ms=runway.lease_remaining_ms(now))

            self._log("RUNWAY_RELEASED", airport=icao, runway=runway_name, callsign=callsign, token=token)
            runway.set_free()
            return RunwayActionResult(RunwayActionStatus.OK, current_token=runway.token)

    def _check_token(self, icao: str, runway: Runway, callsign: str, token: Token,
                     now: float) -> RunwayActionResult | None:
        """Fencing check. Must be called with runway.lock held. None means the request is valid."""
        if runway.token is not None and token < runway.token:
            self._log("STALE_TOKEN_REJECTED", airport=icao, runway=runway.name, callsign=callsign,
                      token=token, detail=f"{token} < current {runway.token}")
            return RunwayActionResult(RunwayActionStatus.STALE_TOKEN, current_token=runway.token,
                                      holder=runway.holder)
        if not runway.is_active(now):
            self._log("NO_ACTIVE_CLEARANCE", airport=icao, runway=runway.name, callsign=callsign, token=token)
            return RunwayActionResult(RunwayActionStatus.NO_ACTIVE_CLEARANCE, current_token=runway.token)
        if token != runway.token:
            self._log("INVALID_TOKEN", airport=icao, runway=runway.name, callsign=callsign,
                      token=token, detail=f"current {runway.token}")
            return RunwayActionResult(RunwayActionStatus.INVALID_TOKEN, current_token=runway.token,
                                      holder=runway.holder)
        if callsign != runway.holder:
            self._log("NOT_HOLDER", airport=icao, runway=runway.name, callsign=callsign,
                      token=token, detail=f"holder is {runway.holder}")
            return RunwayActionResult(RunwayActionStatus.NOT_HOLDER, current_token=runway.token,
                                      holder=runway.holder)
        return None

    # ------------------------------------------------------------------ Lease expiry

    def expire_leases(self) -> int:
        """One pass over all runways; frees every expired lease. Returns how many expired.

        Called periodically (every 200 ms) by the lease-expiry thread. Safety does not depend
        on it: every operation re-checks the deadline itself (Runway.is_active).
        """
        with self.tower.lock:
            runways = [(icao, runway)
                       for icao, airport in self.tower.airports.items()
                       for runway in airport.runways.values()]
        expired = 0
        for icao, runway in runways:
            with runway.lock:
                if self._expire_if_due(icao, runway, self.clock()):
                    expired += 1
        return expired

    def _expire_if_due(self, icao: str, runway: Runway, now: float) -> bool:
        """Must be called with runway.lock held."""
        if runway.status != RunwayStatus.FREE and not runway.is_active(now):
            self._log("LEASE_EXPIRED", airport=icao, runway=runway.name, callsign=runway.holder,
                      token=runway.token)
            runway.set_free()
            return True
        return False

    # ------------------------------------------------------------------ Snapshot (GetRunways / debugging)

    def runway_states(self) -> list[dict]:
        now = self.clock()
        with self.tower.lock:
            epoch = self.tower.epoch
            runways = [(icao, runway)
                       for icao, airport in self.tower.airports.items()
                       for runway in airport.runways.values()]
        states = []
        for icao, runway in runways:
            with runway.lock:
                active = runway.is_active(now)
                states.append({
                    "epoch": epoch,
                    "airport": icao,
                    "runway": runway.name,
                    "status": (runway.status if active else RunwayStatus.FREE).name,
                    "holder": runway.holder if active else None,
                    "token": str(runway.token) if runway.token else None,
                    "lease_remaining_ms": runway.lease_remaining_ms(now) if active else 0,
                })
        return states

    # ------------------------------------------------------------------ Helpers

    def _lookup(self, icao: str, runway_name: str) -> tuple[Airport | None, Runway | None]:
        with self.tower.lock:
            airport = self.tower.airports.get(icao)
            if airport is None:
                return None, None
            return airport, airport.runways.get(runway_name)

    def _owner_epoch(self, icao: str, airport: Airport) -> int | None:
        """Re-check ownership after taking the runway lock (AssignAirports may have run meanwhile).
        Returns the current epoch if we still own this exact airport, otherwise None."""
        with self.tower.lock:
            if self.tower.airports.get(icao) is airport:
                return self.tower.epoch
            return None

    def _log(self, event: str, *, epoch: int | None = None, airport: str | None = None,
             runway: str | None = None, callsign: str | None = None, token: Token | None = None,
             detail: str = "") -> None:
        parts = [f"{event:<21}", f"node={self.tower.node_id}",
                 f"epoch={epoch if epoch is not None else self.tower.epoch}"]
        if airport is not None:
            parts.append(f"airport={airport}")
        if runway is not None:
            parts.append(f"runway={runway}")
        if callsign is not None:
            parts.append(f"callsign={callsign}")
        if token is not None:
            parts.append(f"token={token}")
        if detail:
            parts.append(detail)
        logger.info(" ".join(parts))