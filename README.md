# RunwayGuard — runway clearance as a distributed system

A small distributed service that grants runway clearances. However many aircraft ask at the
same time, and even if a client freezes and wakes up late, **a runway never has two active
clearances**.

Distributed Systems course project (BMDC, FSEGA) — Pascalau Alexandru-Marian.

## Architecture

| Component | Role | Port(s) |
|---|---|---|
| **Registry** | Membership: towers register and send heartbeats; failure detector (SUSPECT > 2 s, DEAD > 4 s); epoch; streams membership changes | 50051 (RegistryService), 50052 (MembershipService) |
| **Tower** × 3 | Owns some airports; grants clearances with a per-runway lock, a 10 s lease and a fencing token `(epoch, counter)` | 50061 (50061–50063 locally) |
| **Gateway** | FastAPI; computes the consistent-hash ring (SHA-256, 16 virtual nodes), assigns airports to towers, routes each request to the owner | 8000 |

```
client ──REST──> Gateway ──gRPC──> Tower (owner of the airport)
                    │                 │
                    └──gRPC (watch)── Registry <──gRPC (register + heartbeat)
```

| Course requirement | Mechanism |
|---|---|
| IPC | gRPC (unary, client-streaming heartbeats, server-streaming membership), REST to clients |
| Concurrency control | per-runway lock + lease + fencing token (Tower) |
| Service discovery | registry with registration, heartbeats, failure detection, WatchMembership |
| Data partitioning | consistent hashing of airports (ICAO codes) over towers, with epochs |

## Run with Docker

```bash
docker compose up --build        # registry, tower-1..3, gateway
```

- Swagger UI: http://localhost:8000/docs
- Cluster state (members, epoch, airport → tower): `GET http://localhost:8000/cluster`
- Runway state from every tower: `GET http://localhost:8000/runways`

Crash and restart a tower:

```bash
docker compose kill tower-1      # SIGKILL: SUSPECT after ~2 s, DEAD after ~4 s, its airports move
docker compose start tower-1     # registers again (new epoch), gets its airports back
```

## Demo (the 3 scenarios)

With the system running, from the repo root (standard library only, no venv needed):

```bash
python3 demo/demo.py             # all: contention, zombie, failure
python3 demo/demo.py zombie      # or one of: contention | zombie | failure
```

| Scenario | What it shows |
|---|---|
| Contention (LRCL 07/25) | 20 simultaneous requests → 1 GRANTED, 19 DENIED; tokens strictly increase |
| Zombie (LROP 08R/26L) | a client whose lease expired comes back with an old token → `STALE_TOKEN` |
| Node failure | the tower owning the most airports is killed; only its airports move; service resumes after ~4 s |

## Clearance API

| Method | Path | Body |
|---|---|---|
| POST | `/clearance/request` | `{"airport": "LRCL", "runway": "07/25", "callsign": "ROT123", "type": "TAKEOFF"}` |
| POST | `/clearance/enter` | `{"airport": "LRCL", "runway": "07/25", "callsign": "ROT123", "token": {"epoch": 3, "counter": 1}}` |
| POST | `/clearance/release` | same as enter |

Statuses: `GRANTED`, `DENIED`, `NOT_OWNER`, `UNKNOWN_RUNWAY`; for enter/release `OK`, `STALE_TOKEN`,
`INVALID_TOKEN`, `NOT_HOLDER`, `NO_ACTIVE_CLEARANCE`. HTTP 503 when the owner tower is SUSPECT or does not answer.

## Run locally (without Docker)

Each module is a separate uv project (Python 3.14). In five terminals:

```bash
cd Registry/src && uv run app.py
cd Tower/src && NODE_ID=tower-1 ADVERTISED_ADDRESS=localhost:50061 uv run app.py
cd Tower/src && NODE_ID=tower-2 ADVERTISED_ADDRESS=localhost:50062 uv run app.py
cd Tower/src && NODE_ID=tower-3 ADVERTISED_ADDRESS=localhost:50063 uv run app.py
cd Gateway/src && uv run uvicorn app:app --port 8000
```

For the failure scenario locally, stop a tower with Ctrl+C (or `kill -9`) and start it again.

## Tests

```bash
cd Tower && uv run pytest        # clearance logic, contention with 20 threads, gRPC
cd Registry && uv run pytest     # failure detector, epochs, membership stream
cd Gateway && uv run pytest      # ring (only the failed node's airports move), cluster state
```

## Configuration (environment variables)

| Component | Variables (defaults) |
|---|---|
| Registry | `REGISTRY_PORT=50051`, `MEMBERSHIP_PORT=50052`, `SUSPECT_AFTER=2.0`, `DEAD_AFTER=4.0`, `FAILURE_CHECK_INTERVAL=0.5` |
| Tower | `NODE_ID=tower-1`, `ADVERTISED_ADDRESS=localhost:50061`, `LISTEN_PORT` (port of the address), `REGISTRY_ADDRESS=localhost:50051`, `LEASE_SECONDS=10`, `HEARTBEAT_INTERVAL=1.0`, `EXPIRY_CHECK_INTERVAL=0.2` |
| Gateway | `MEMBERSHIP_ADDRESS=localhost:50052`, `AIRPORTS_FILE=src/airports.json`, `RPC_TIMEOUT=1.0`, `VIRTUAL_NODES=16`, `RECONNECT_DELAY=1.0` |

## Limitations

- **No replication**: when a tower crashes, the clearances it held are lost; the new owner starts
  with every runway FREE (`RUNWAY_STATE_RESET`). The same happens when airports move back after
  the tower rejoins.
- The registry and the gateway are single points of failure.
- Failure detection is timeout based: a slow tower can be declared dead; fencing tokens keep the
  runway state safe in that case.
- Simplified ATC rules: one aircraft per runway, no wake-turbulence separation, simulated traffic.
