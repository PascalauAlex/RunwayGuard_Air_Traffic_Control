#!/usr/bin/env python3
"""RunwayGuard demo: the 3 scenarios, run against a live system through the gateway.

Start the system first:   docker compose up --build
Then, from the repo root: python3 demo/demo.py            (all scenarios)
                          python3 demo/demo.py zombie     (only one)

Only the Python standard library is used, so no virtual environment is needed.
"""
from __future__ import annotations

import argparse
import json
import shlex
import subprocess
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKS: list[tuple[str, bool]] = []


# ------------------------------------------------------------------ output helpers

def title(text: str) -> None:
    print(f"\n{'=' * 78}\n{text}\n{'=' * 78}", flush=True)


def step(text: str) -> None:
    print(f"  > {text}", flush=True)


def check(description: str, ok: bool) -> bool:
    CHECKS.append((description, ok))
    print(f"    [{'OK' if ok else 'FAIL'}] {description}", flush=True)
    return ok


def show_token(token: dict | None) -> str:
    return token["display"] if token else "-"


# ------------------------------------------------------------------ gateway client

class Gateway:
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")

    def call(self, method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
        data = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(self.base_url + path, data=data, method=method,
                                         headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as err:
            payload = err.read()
            return err.code, json.loads(payload) if payload else {}

    def get(self, path: str) -> dict:
        return self.call("GET", path)[1]

    def request(self, airport: str, runway: str, callsign: str, kind: str = "TAKEOFF") -> tuple[int, dict]:
        return self.call("POST", "/clearance/request",
                         {"airport": airport, "runway": runway, "callsign": callsign, "type": kind})

    def enter(self, airport: str, runway: str, callsign: str, token: dict) -> tuple[int, dict]:
        return self.call("POST", "/clearance/enter", {"airport": airport, "runway": runway, "callsign": callsign,
                                                      "token": {"epoch": token["epoch"], "counter": token["counter"]}})

    def release(self, airport: str, runway: str, callsign: str, token: dict) -> tuple[int, dict]:
        return self.call("POST", "/clearance/release", {"airport": airport, "runway": runway, "callsign": callsign,
                                                        "token": {"epoch": token["epoch"], "counter": token["counter"]}})

    def wait_until_synced(self, timeout: float = 30.0) -> dict:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                cluster = self.get("/cluster")
                if cluster.get("synced") and cluster.get("owners"):
                    return cluster
            except (urllib.error.URLError, ConnectionError):
                pass
            time.sleep(0.5)
        sys.exit(f"The gateway at {self.base_url} is not ready (is `docker compose up` running?)")


# ------------------------------------------------------------------ scenarios

def contention(gw: Gateway, airport: str = "LRCL", runway: str = "07/25") -> None:
    title(f"1. CONTENTION - 20 aircraft ask for {airport} {runway} at the same time")
    with ThreadPoolExecutor(max_workers=20) as pool:
        results = list(pool.map(lambda i: gw.request(airport, runway, f"FLT{i:03d}")[1], range(20)))
    granted = [r for r in results if r.get("status") == "GRANTED"]
    denied = [r for r in results if r.get("status") == "DENIED"]
    step(f"GRANTED: {len(granted)}, DENIED: {len(denied)}")
    check("exactly one request is GRANTED", len(granted) == 1)
    check("the other 19 are DENIED (OCCUPIED)", len(denied) == 19)
    if not granted:
        return
    winner = granted[0]
    step(f"winner {winner['holder']} with {show_token(winner['token'])} (tower {winner['node_id']})")
    check("every DENIED names the winner as holder", all(r.get("holder") == winner["holder"] for r in denied))

    gw.enter(airport, runway, winner["holder"], winner["token"])
    gw.release(airport, runway, winner["holder"], winner["token"])
    step("winner entered and vacated the runway; now 5 aircraft use it one after another:")

    tokens = []
    for i in range(5):
        callsign = f"SEQ{i + 1}"
        granted_one = gw.request(airport, runway, callsign)[1]
        tokens.append((granted_one["token"]["epoch"], granted_one["token"]["counter"]))
        gw.release(airport, runway, callsign, granted_one["token"])
        step(f"{callsign}: {show_token(granted_one['token'])}")
    check("fencing tokens strictly increase", all(a < b for a, b in zip(tokens, tokens[1:])))


def zombie(gw: Gateway, lease: float, airport: str = "LROP", runway: str = "08R/26L") -> None:
    title(f"2. ZOMBIE - {airport} {runway}: a client that wakes up after its lease expired")
    _, first = gw.request(airport, runway, "ROT123")
    if first.get("status") != "GRANTED":
        step(f"runway busy ({first.get('holder')}), waiting {lease:.0f}s for its lease to expire")
        time.sleep(lease + 0.5)
        _, first = gw.request(airport, runway, "ROT123")
    check("ROT123 gets the runway", first.get("status") == "GRANTED")
    if first.get("status") != "GRANTED":
        return
    step(f"ROT123 cleared with {show_token(first['token'])}, then freezes (GC pause, network...) "
         f"for {lease + 0.5:.1f}s")
    time.sleep(lease + 0.5)

    _, second = gw.request(airport, runway, "WZZ456")
    step(f"lease expired -> WZZ456 cleared with {show_token(second.get('token'))}")
    check("WZZ456 gets the runway after the lease expired", second.get("status") == "GRANTED")
    if second.get("status") != "GRANTED":
        return
    check("WZZ456's token is bigger", (second["token"]["epoch"], second["token"]["counter"]) >
          (first["token"]["epoch"], first["token"]["counter"]))

    _, late = gw.enter(airport, runway, "ROT123", first["token"])
    step(f"ROT123 wakes up and tries to enter with {show_token(first['token'])}: {late.get('status')} "
         f"(current {show_token(late.get('current_token'))}, holder {late.get('holder')})")
    check("the tower rejects the old token (STALE_TOKEN)", late.get("status") == "STALE_TOKEN")
    check("the runway still belongs to WZZ456", late.get("holder") == "WZZ456")

    _, entered = gw.enter(airport, runway, "WZZ456", second["token"])
    _, released = gw.release(airport, runway, "WZZ456", second["token"])
    check("WZZ456 enters and vacates normally", entered.get("status") == "OK" and released.get("status") == "OK")


def failure(gw: Gateway, stop_cmd: str, start_cmd: str) -> None:
    title("3. NODE FAILURE - crash the tower that owns the most airports")
    before = gw.wait_until_synced()
    assignments = before["assignments"]
    victim = max(assignments, key=lambda node: len(assignments[node]))
    victim_airports = assignments[victim]
    runways = {a["icao_code"]: a["runways"][0]["name"] for a in gw.get("/airports")["airports"]}
    airport = victim_airports[0]
    step(f"epoch {before['epoch']}, owners: {assignments}")
    step(f"crashing {victim} (owns {victim_airports}): {stop_cmd.format(node=victim)}")

    started = time.monotonic()
    subprocess.run(shlex.split(stop_cmd.format(node=victim)), cwd=ROOT, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    unavailable, granted, attempt = 0, None, 0
    while time.monotonic() - started < 20:
        attempt += 1
        code, body = gw.request(airport, runways[airport], f"AFR{attempt:03d}")
        if code == 200 and body.get("status") == "GRANTED":
            granted = body
            break
        if code == 503:
            unavailable += 1
        time.sleep(0.25)
    downtime = time.monotonic() - started

    check(f"{airport} is served again after the crash", granted is not None)
    if granted is None:
        return
    step(f"{unavailable} requests got 503 while {victim} was SUSPECT/DEAD")
    step(f"first GRANTED on {airport} after {downtime:.2f}s, by {granted['node_id']} with "
         f"{show_token(granted['token'])} (new epoch)")
    check("the new owner is another tower", granted["node_id"] != victim)

    after = gw.get("/cluster")
    moved = sorted(a for a in before["owners"] if before["owners"][a] != after["owners"].get(a))
    step(f"epoch {after['epoch']}, owners: {after['assignments']}")
    check(f"only the airports of {victim} moved ({moved})", moved == sorted(victim_airports))

    step(f"restarting {victim}: {start_cmd.format(node=victim)}")
    subprocess.run(shlex.split(start_cmd.format(node=victim)), cwd=ROOT, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    deadline = time.monotonic() + 30
    back = None
    while time.monotonic() < deadline:
        cluster = gw.get("/cluster")
        if victim in cluster["assignments"] and cluster["epoch"] > after["epoch"]:
            back = cluster
            break
        time.sleep(0.5)
    check(f"{victim} joined again and got its airports back", back is not None and
          back["assignments"].get(victim) == victim_airports)
    if back:
        step(f"epoch {back['epoch']}, owners: {back['assignments']}")


# ------------------------------------------------------------------ main

def main() -> None:
    parser = argparse.ArgumentParser(description="RunwayGuard demo scenarios")
    parser.add_argument("scenario", nargs="?", default="all", choices=["all", "contention", "zombie", "failure"])
    parser.add_argument("--gateway", default="http://localhost:8000")
    parser.add_argument("--lease", type=float, default=10.0, help="LEASE_SECONDS of the towers")
    parser.add_argument("--stop-cmd", default="docker compose kill {node}",
                        help="command that crashes a tower ({node} = tower name)")
    parser.add_argument("--start-cmd", default="docker compose start {node}",
                        help="command that starts a tower again")
    args = parser.parse_args()

    gw = Gateway(args.gateway)
    cluster = gw.wait_until_synced()
    print(f"Gateway ready: epoch {cluster['epoch']}, owners {cluster['assignments']}")

    if args.scenario in ("all", "contention"):
        contention(gw)
    if args.scenario in ("all", "zombie"):
        zombie(gw, args.lease)
    if args.scenario in ("all", "failure"):
        failure(gw, args.stop_cmd, args.start_cmd)

    failed = [description for description, ok in CHECKS if not ok]
    title(f"RESULT: {len(CHECKS) - len(failed)}/{len(CHECKS)} checks passed")
    for description in failed:
        print(f"  FAIL: {description}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
