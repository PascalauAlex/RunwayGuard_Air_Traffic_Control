<p align="center">
  <img src="docs/banner.svg" alt="RunwayGuard: a runway at dusk with a control tower and a departing aircraft" width="100%">
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.14-3776AB?style=for-the-badge&logo=python&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-REST-009688?style=for-the-badge&logo=fastapi&logoColor=white">
  <img alt="gRPC" src="https://img.shields.io/badge/gRPC-streaming-244C5A?style=for-the-badge">
  <img alt="Protocol Buffers" src="https://img.shields.io/badge/Protocol_Buffers-proto3-4285F4?style=for-the-badge">
  <img alt="Pydantic" src="https://img.shields.io/badge/Pydantic-v2-E92063?style=for-the-badge&logo=pydantic&logoColor=white">
  <br>
  <img alt="Swagger" src="https://img.shields.io/badge/Swagger-OpenAPI-85EA2D?style=for-the-badge&logo=swagger&logoColor=black">
  <img alt="Docker" src="https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white">
  <img alt="uv" src="https://img.shields.io/badge/uv-managed-DE5FE9?style=for-the-badge&logo=uv&logoColor=white">
  <img alt="pytest" src="https://img.shields.io/badge/pytest-52_tests-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white">
  <br>
  <a href="https://github.com/PascalauAlex/RunwayGuard_Air_Traffic_Control/actions/workflows/tests.yml"><img alt="Tests" src="https://github.com/PascalauAlex/RunwayGuard_Air_Traffic_Control/actions/workflows/tests.yml/badge.svg"></a>
</p>

<h3 align="center">✈️ One runway, one clearance. Always. ✈️</h3>

<p align="center">
  A distributed service that grants runway clearances across several airports.<br>
  However many aircraft ask at the same moment, and even if a client freezes and wakes up late,<br>
  <b>a runway never has two active clearances</b>.
</p>

<p align="center"><i>Built by Pascalau Alexandru-Marian · Python · gRPC · FastAPI · Docker</i></p>

---

## ✨ Highlights

| | Feature | Where |
|---|---|---|
| 🔒 | **Per-runway lock**: simultaneous requests for the same runway are serialized, while different runways are handled in parallel | `Tower/src/clearance.py` |
| ⏱️ | **Lease (10 s)**: a clearance expires on its own if the aircraft disappears; measured on the monotonic clock | `Tower/src/models/runway.py` |
| 🎟️ | **Fencing token `(epoch, counter)`**: a late client with an old token is rejected with `STALE_TOKEN` | `Tower/src/models/token.py` |
| 🧭 | **Consistent hashing**: SHA-256 positions, 16 virtual nodes; when a tower dies only its airports move | `Gateway/src/consistent_hashing.py` |
| 💓 | **Heartbeats + failure detector**: SUSPECT after 2 s, DEAD after 4 s, automatic re-registration | `Registry/src/services/failure_detector.py` |
| 📡 | **Membership stream**: snapshot, `SNAPSHOT_END`, then every change, pushed to the gateway | `Registry/src/services/MembershipServiceImpl.py` |
| 🔢 | **Epochs**: every membership change gets a new epoch, so tokens keep growing even when an airport changes tower | `Registry/src/models/Registry.py` |
| 🔁 | **Self-healing connections**: towers re-register, the gateway reconnects to the registry and to restarted towers | `Tower/src/services/hearthbeat_service.py`, `Gateway/src/services/` |
| 🌐 | **REST + Swagger UI** for clients, **gRPC** between components | `Gateway/src/app.py` |
| 🐳 | **One command** to run everything: `docker compose up --build` | `docker-compose.yml` |
| 🎬 | **Demo script** with the 3 scenarios and automatic checks | `demo/demo.py` |
| 🧪 | **52 tests**: logic, 20-thread contention, gRPC round trips, ring properties | `*/tests/` |

---

## 🏗️ Architecture

```mermaid
flowchart LR
    C["👤 Client<br/>curl · Swagger UI · demo.py"] -- "REST :8000" --> G

    subgraph compose["🐳 docker compose"]
        G["🌐 Gateway<br/>FastAPI · hash ring · routing"]
        R["🗂️ Registry<br/>membership · failure detector · epoch"]
        T1["🗼 tower-1"]
        T2["🗼 tower-2"]
        T3["🗼 tower-3"]
    end

    G -- "WatchMembership (stream) :50052" --> R
    T1 -- "Register + Heartbeat :50051" --> R
    T2 -- "Register + Heartbeat :50051" --> R
    T3 -- "Register + Heartbeat :50051" --> R
    G -- "AssignAirports · Clearance RPCs :50061" --> T1
    G -- "AssignAirports · Clearance RPCs :50061" --> T2
    G -- "AssignAirports · Clearance RPCs :50061" --> T3
```

| Component | What it does | Ports |
|---|---|---|
| 🗂️ **Registry** | Knows which towers exist and whether they are alive. Towers register and send a heartbeat every second; a failure detector marks them SUSPECT or DEAD and bumps the epoch; the gateway follows every change through a stream. | `50051` RegistryService (towers) · `50052` MembershipService (gateway) |
| 🗼 **Tower** ×3 | Owns some airports and is the only one allowed to grant clearances on their runways: lock, lease, fencing token. One image, three containers. | `50061` TowerService |
| 🌐 **Gateway** | Builds the hash ring from the membership, tells each tower which airports it owns (`AssignAirports`) and forwards every client request to the owner tower, with a 1 s deadline. It decides nothing about runways. | `8000` REST + Swagger |

### 🧱 Distributed systems building blocks

| Building block | How RunwayGuard uses it |
|---|---|
| **IPC** | gRPC with all three call styles: unary (clearances), client streaming (heartbeats), server streaming (membership); REST/JSON towards clients |
| **Concurrency control** | per-runway lock + lease + fencing token inside the tower that owns the runway |
| **Service discovery** | registry with registration, heartbeats, failure detection and a membership stream; no tower address is hard-coded in the gateway |
| **Data partitioning** | airports (ICAO codes) partitioned over towers with consistent hashing and epochs |

---

## 🔄 How a clearance works

Every request goes through the gateway to the tower that owns the airport. The example below is the
**zombie** scenario: an aircraft that freezes, loses its lease and comes back with an old token.

```mermaid
sequenceDiagram
    autonumber
    participant A as ✈️ ROT123
    participant B as ✈️ WZZ456
    participant G as 🌐 Gateway
    participant T as 🗼 Owner of LROP

    A->>G: POST /clearance/request (LROP 08R/26L)
    G->>T: RequestClearance
    T-->>A: GRANTED, token T 3.1, lease 10 s
    Note over A: freezes (GC pause, network...)
    Note over T: 10 s pass, LEASE_EXPIRED, runway FREE
    B->>G: POST /clearance/request
    G->>T: RequestClearance
    T-->>B: GRANTED, token T 3.2
    A->>G: POST /clearance/enter (token T 3.1)
    G->>T: EnterRunway
    T-->>A: STALE_TOKEN (current T 3.2, holder WZZ456)
    B->>G: POST /clearance/enter (token T 3.2)
    G->>T: EnterRunway
    T-->>B: OK, ON_RUNWAY, lease renewed
    B->>G: POST /clearance/release
    G->>T: ReleaseRunway
    T-->>B: OK, runway FREE
```

> Responses travel back through the gateway; the arrows go straight to the aircraft only to keep the diagram short.

### 🛬 Runway states (inside a tower)

```mermaid
stateDiagram-v2
    direction LR
    [*] --> FREE
    FREE --> CLEARED: RequestClearance, new token
    CLEARED --> ON_RUNWAY: EnterRunway with current token, lease renewed
    CLEARED --> FREE: ReleaseRunway or lease expired
    ON_RUNWAY --> FREE: ReleaseRunway or lease expired
```

- A lease is active only while its deadline is in the future: **every operation re-checks the deadline itself**, so safety never depends on the 200 ms expiry thread.
- The runway keeps its last token even when FREE, so a late client is told `STALE_TOKEN`, not just "no clearance".
- The same aircraft asking again while it holds the runway gets the **same token** (safe retries).

### 🗼 Tower states (inside the registry)

```mermaid
stateDiagram-v2
    direction LR
    [*] --> ALIVE: Register, epoch + 1
    ALIVE --> SUSPECT: no heartbeat for 2 s
    SUSPECT --> ALIVE: heartbeat, NODE_RECOVERED
    SUSPECT --> DEAD: no heartbeat for 4 s, epoch + 1
    DEAD --> ALIVE: Register again, epoch + 1
```

- **SUSPECT**: the tower stays in the ring, but the gateway answers `503` for its airports.
- **DEAD**: the tower leaves the ring; its airports move to the next tower clockwise and start with every runway FREE (`RUNWAY_STATE_RESET`).
- A heartbeat from a DEAD or unknown tower gets `NOT_FOUND`, and the tower registers again by itself.

### 🧭 What moves when a tower dies

Real output of the failure scenario: only the airports of the crashed tower change owner.

| Airport | Before (epoch 3) | tower-1 killed (epoch 4) | tower-1 back (epoch 5) |
|---|---|---|---|
| 🛫 LRCL Cluj | tower-1 | **tower-3** | tower-1 |
| 🛫 LRIA Iași | tower-1 | **tower-2** | tower-1 |
| 🛫 LRTR Timișoara | tower-2 | tower-2 | tower-2 |
| 🛫 LROP Bucharest | tower-3 | tower-3 | tower-3 |
| 🛫 LRSB Sibiu | tower-3 | tower-3 | tower-3 |

---

## 🚀 Quick start with Docker

```bash
docker compose up --build
```

Then open:

- 📘 **Swagger UI**: <http://localhost:8000/docs>
- 🗺️ **Cluster** (members, epoch, airport → tower): <http://localhost:8000/cluster>
- 🛬 **Runways** (live state from every tower): <http://localhost:8000/runways>

Crash a tower and bring it back:

```bash
docker compose kill tower-1     # 💥 SIGKILL: SUSPECT after ~2 s, DEAD after ~4 s, its airports move
docker compose start tower-1    # 🔁 registers again (new epoch) and gets its airports back
docker compose logs -f          # 📜 follow what every component decides
docker compose down             # 🧹 stop and remove everything
```

---

## 🎬 Demo

With the system running, from the repo root (Python standard library only, no venv needed):

```bash
python3 demo/demo.py              # all three scenarios
python3 demo/demo.py contention   # or: contention | zombie | failure
```

| Scenario | What happens | Checked automatically |
|---|---|---|
| 🏁 **Contention** · LRCL 07/25 | 20 aircraft ask at the same instant, then 5 use the runway one after another | 1 GRANTED, 19 DENIED naming the winner, tokens strictly increase |
| 🧟 **Zombie** · LROP 08R/26L | ROT123 freezes past its lease, WZZ456 gets the runway, ROT123 wakes up | the old token gets `STALE_TOKEN`, the runway stays with WZZ456 |
| 💥 **Node failure** | the tower with the most airports is killed, then started again | service resumes after ~4 s, only its airports moved, it gets them back |

<details>
<summary>📺 Sample output (shortened)</summary>

```text
==============================================================================
1. CONTENTION - 20 aircraft ask for LRCL 07/25 at the same time
==============================================================================
  > GRANTED: 1, DENIED: 19
    [OK] exactly one request is GRANTED
    [OK] the other 19 are DENIED (OCCUPIED)
  > winner FLT001 with T 3.1 (tower tower-1)
    [OK] every DENIED names the winner as holder
  > SEQ1: T 3.2
  > SEQ2: T 3.3
  > SEQ3: T 3.4
  > SEQ4: T 3.5
  > SEQ5: T 3.6
    [OK] fencing tokens strictly increase

==============================================================================
2. ZOMBIE - LROP 08R/26L: a client that wakes up after its lease expired
==============================================================================
  > ROT123 cleared with T 3.1, then freezes (GC pause, network...)
  > lease expired -> WZZ456 cleared with T 3.2
  > ROT123 wakes up and tries to enter with T 3.1: STALE_TOKEN (current T 3.2, holder WZZ456)
    [OK] the tower rejects the old token (STALE_TOKEN)
    [OK] the runway still belongs to WZZ456

==============================================================================
3. NODE FAILURE - crash the tower that owns the most airports
==============================================================================
  > crashing tower-1 (owns ['LRCL', 'LRIA'])
  > 16 requests got 503 while tower-1 was SUSPECT/DEAD
  > first GRANTED on LRCL after 4.04s, by tower-3 with T 4.1 (new epoch)
    [OK] only the airports of tower-1 moved (['LRCL', 'LRIA'])
    [OK] tower-1 joined again and got its airports back

==============================================================================
RESULT: 14/14 checks passed
==============================================================================
```

</details>

---

## 🌐 REST API (Gateway)

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | 💚 health check |
| `GET` | `/airports` | 🛫 airports and runways from `airports.json` |
| `GET` | `/cluster` | 🗺️ members (ALIVE / SUSPECT), epoch, routing table, assignments |
| `GET` | `/runways` | 🛬 state of every runway, asked from every ALIVE tower |
| `POST` | `/clearance/request` | 🛫 ask for a runway |
| `POST` | `/clearance/enter` | 🛬 the aircraft is on the runway (needs the current token) |
| `POST` | `/clearance/release` | ✅ runway vacated (needs the current token) |

```bash
curl -s -X POST localhost:8000/clearance/request \
  -H 'content-type: application/json' \
  -d '{"airport": "LRCL", "runway": "07/25", "callsign": "ROT123", "type": "TAKEOFF"}'
```

```json
{
  "status": "GRANTED",
  "token": { "epoch": 3, "counter": 1, "display": "T 3.1" },
  "holder": "ROT123",
  "lease_remaining_ms": 10000,
  "reason": null,
  "node_id": "tower-1",
  "epoch": 3
}
```

```bash
curl -s -X POST localhost:8000/clearance/enter \
  -H 'content-type: application/json' \
  -d '{"airport": "LRCL", "runway": "07/25", "callsign": "ROT123", "token": {"epoch": 3, "counter": 1}}'
```

| Result | Statuses |
|---|---|
| `/clearance/request` | 🟢 `GRANTED` · 🟠 `DENIED` (with `holder`, reason `OCCUPIED`) · ⚪ `NOT_OWNER` · ⚪ `UNKNOWN_RUNWAY` |
| `/clearance/enter`, `/clearance/release` | 🟢 `OK` · 🔴 `STALE_TOKEN` · 🔴 `INVALID_TOKEN` · 🟠 `NOT_HOLDER` · 🟠 `NO_ACTIVE_CLEARANCE` |
| HTTP errors | `404 UNKNOWN_AIRPORT` · `503 OWNER_UNAVAILABLE` (owner SUSPECT or not answering) · `503 NO_TOWERS` · `422` invalid body |

---

## 📡 gRPC contracts

| Service | Server → client | Method | Style | Purpose |
|---|---|---|---|---|
| `RegistryService` | Registry ← Tower | `Register` | unary | join (or join again), returns the epoch |
| | | `HearthBeat` | client streaming | one message per second; `NOT_FOUND` means "register again" |
| `MembershipService` | Registry → Gateway | `ListNodes` | unary | current members and epoch |
| | | `WatchMembership` | server streaming | `NODE_ALIVE`… `SNAPSHOT_END`, then `NODE_JOINED` / `SUSPECT` / `RECOVERED` / `DEAD` |
| `TowerService` | Tower ← Gateway | `AssignAirports` | unary | airports owned in an epoch (older epochs are ignored) |
| | | `RequestClearance` | unary | lock + lease, returns a fencing token |
| | | `EnterRunway` | unary | on the runway, renews the lease |
| | | `ReleaseRunway` | unary | runway vacated |
| | | `GetRunways` | unary | runway states for `/runways` |

The `.proto` files live in each module's `src/proto/` (the same contract is copied, identical, in the server and the client module), with the generated Python code next to them.

---

## 🧩 Inside each component

<details>
<summary>🗂️ <b>Registry</b></summary>

- `models/Registry.py`: thread-safe membership (one lock): register, heartbeat, failure check, subscriptions. Snapshot and subscription are taken under the same lock, so no event can fall between them.
- `services/RegistryServiceImpl.py`: `Register` (always a new epoch: a tower that registers again may have restarted and lost its state) and `HearthBeat`.
- `services/MembershipServiceImpl.py`: `ListNodes` and `WatchMembership` (one queue per subscriber, closed when the client leaves).
- `services/failure_detector.py`: thread, every 500 ms: ALIVE → SUSPECT (> 2 s) → DEAD (> 4 s).
- `app.py`: two gRPC servers (50051, 50052), the detector thread, clean shutdown on Ctrl+C / `docker stop`.
</details>

<details>
<summary>🗼 <b>Tower</b></summary>

- `clearance.py`: all the runway logic, no gRPC: `assign_airports`, `request_clearance`, `enter_runway`, `release_runway`, `expire_leases`, one log line per transition. The clock is injected, so tests move time without sleeping.
- `models/`: `Token` (ordered `(epoch, counter)`), `Runway` (status, holder, token, counter, lease deadline, its own lock), `Airport`, `Tower`, result types.
- `servicer.py` + `grpc_server.py`: TowerService; validates input (`INVALID_ARGUMENT`), refuses an assignment meant for another tower (`FAILED_PRECONDITION`), converts `_pb2` ↔ models.
- `services/hearthbeat_service.py`: register, keep the heartbeat stream open, reconnect with backoff, register again on `NOT_FOUND`.
- `services/lease_expiry_service.py`: thread that frees expired leases every 200 ms.
- Locking rule: a runway lock may briefly take the tower lock (ownership re-check), never the other way round, so there is no deadlock.
</details>

<details>
<summary>🌐 <b>Gateway</b></summary>

- `services/cluster_state.py`: members, epoch, ring, routing table (ICAO → tower), assignments. Lives in the event loop, so it needs no lock.
- `services/membership_client_service.py`: background task on `WatchMembership`: builds the state from the snapshot, applies every event, reconnects if the registry goes away (routing keeps working on the last known state).
- `services/assign_airports_service.py`: sends `AssignAirports` to every tower in parallel after each ring change.
- `services/clearance_service.py`: routes requests to the owner; `503` if it is SUSPECT or silent; on `NOT_OWNER` it resends the assignment and retries once.
- `services/tower_client.py`: one gRPC channel per tower, short reconnect backoff, fresh channel when a tower joins again.
- `consistent_hashing.py`: SHA-256 positions (FNV-1a put all five airports on one tower), 16 virtual nodes, first virtual node clockwise.
</details>

---

## 💻 Run locally (without Docker)

Each module is its own [uv](https://docs.astral.sh/uv/) project (Python 3.14). Five terminals:

```bash
cd Registry/src && uv run app.py
cd Tower/src && NODE_ID=tower-1 ADVERTISED_ADDRESS=localhost:50061 uv run app.py
cd Tower/src && NODE_ID=tower-2 ADVERTISED_ADDRESS=localhost:50062 uv run app.py
cd Tower/src && NODE_ID=tower-3 ADVERTISED_ADDRESS=localhost:50063 uv run app.py
cd Gateway/src && uv run uvicorn app:app --port 8000
```

For the failure scenario locally, stop a tower with Ctrl+C (or `kill -9`) and start it again.

---

## 🧪 Tests

🤖 **GitHub Actions** runs everything on every push (`.github/workflows/tests.yml`): the three test
suites in parallel, then an end-to-end job that builds the Docker images, starts the system with
`docker compose` and runs the 3 demo scenarios.

```bash
cd Tower && uv run pytest       # 21 tests
cd Registry && uv run pytest    # 16 tests
cd Gateway && uv run pytest     # 15 tests
```

| Suite | Covers |
|---|---|
| 🗼 Tower | grant/deny, lease expiry with a fake clock, expired lease rejected before the expiry thread runs, zombie (`STALE_TOKEN`), `NOT_HOLDER`, `INVALID_TOKEN`, assignments keep/reset/drop airports, bigger tokens after an epoch change, **20 threads → exactly 1 GRANTED**, full gRPC round trips |
| 🗂️ Registry | epochs, SUSPECT → DEAD → re-register, recovery without a new epoch, ordered event stream for subscribers, `NOT_FOUND` heartbeat, `WatchMembership` over real gRPC |
| 🌐 Gateway | ring: stable positions, spread over towers, **removing a tower moves only its airports**, clockwise lookup; cluster state: snapshot, dead/suspect/rejoin, assignments |

---

## ⚙️ Configuration

All settings are environment variables (already set in `docker-compose.yml`).

| Component | Variable | Default |
|---|---|---|
| 🗂️ Registry | `REGISTRY_PORT` · `MEMBERSHIP_PORT` | `50051` · `50052` |
| | `SUSPECT_AFTER` · `DEAD_AFTER` · `FAILURE_CHECK_INTERVAL` | `2.0` · `4.0` · `0.5` s |
| 🗼 Tower | `NODE_ID` · `ADVERTISED_ADDRESS` · `LISTEN_PORT` | `tower-1` · `localhost:50061` · port of the address |
| | `REGISTRY_ADDRESS` | `localhost:50051` |
| | `LEASE_SECONDS` · `HEARTBEAT_INTERVAL` · `EXPIRY_CHECK_INTERVAL` | `10` · `1.0` · `0.2` s |
| 🌐 Gateway | `MEMBERSHIP_ADDRESS` · `AIRPORTS_FILE` | `localhost:50052` · `src/airports.json` |
| | `RPC_TIMEOUT` · `VIRTUAL_NODES` · `RECONNECT_DELAY` | `1.0` s · `16` · `1.0` s |

---

## 🛫 Airports in the demo

| ICAO | IATA | Airport | Runways |
|---|---|---|---|
| LRCL | CLJ | Avram Iancu Cluj International Airport | 07/25 |
| LROP | OTP | Bucharest Henri Coandă International Airport | 08R/26L · 08L/26R |
| LRTR | TSR | Timișoara Traian Vuia International Airport | 11/29 |
| LRIA | IAS | Iași International Airport | 14/32 |
| LRSB | SBZ | Sibiu International Airport | 09/27 |

A runway is locked as a **physical runway** (`07/25`): both ends are the same asphalt.

---

## 🗂️ Project structure

```text
.
├── 🐳 docker-compose.yml            registry + 3 towers + gateway
├── 🎬 demo/demo.py                  the 3 scenarios with automatic checks
├── 🖼️ docs/banner.svg
├── 🗂️ Registry/
│   ├── Dockerfile · pyproject.toml · uv.lock
│   ├── src/
│   │   ├── app.py · grpc_server.py
│   │   ├── models/        Registry, Node, NodeStatusEnum, MembershipChange
│   │   ├── services/      RegistryServiceImpl, MembershipServiceImpl, failure_detector
│   │   └── proto/         registry_service.proto, membership.proto (+ generated code)
│   └── tests/             unit/ · integration/
├── 🗼 Tower/
│   ├── Dockerfile · pyproject.toml · uv.lock
│   ├── src/
│   │   ├── app.py · clearance.py · servicer.py · grpc_server.py
│   │   ├── models/        token, runway, airport, tower, results, enums
│   │   ├── services/      heartbeat (register + reconnect), lease expiry
│   │   └── proto/         tower_service.proto, registry_service.proto (+ generated code)
│   └── tests/             unit/ · integration/
└── 🌐 Gateway/
    ├── Dockerfile · pyproject.toml · uv.lock
    ├── src/
    │   ├── app.py · config.py · consistent_hashing.py · airports.json
    │   ├── dto/           request / runway action bodies
    │   ├── models/        airport, runway, node, aircraft
    │   ├── services/      cluster state, membership watcher, assignments, routing, tower clients
    │   └── proto/         membership.proto, tower_service.proto (+ generated code)
    └── tests/unit/
```

---

## ⚠️ Limitations

- **No replication**: when a tower crashes, the clearances it held are lost and the new owner starts with every runway FREE. The same happens when airports move back after the tower rejoins.
- The **registry and the gateway are single points of failure**.
- Failure detection is **timeout based**: a slow tower can be declared dead by mistake; fencing tokens keep the runway state safe in that case.
- **Simplified ATC rules**: one aircraft per runway, no wake-turbulence separation, simulated traffic.

## 🔭 Future work

- Replicate each airport on a second tower, then Raft per shard, so failover keeps active clearances.
- Gossip-based membership (SWIM style) instead of a central registry.
- Live ADS-B traffic (OpenSky) instead of simulated callsigns.
- A web console showing the ring, the runways and the event log in real time.

## 📚 References

- Martin Kleppmann, [*How to do distributed locking*](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html) — leases and fencing tokens.
- Martin Kleppmann, [*Distributed Systems* lecture notes, University of Cambridge](https://www.cl.cam.ac.uk/teaching/2122/ConcDisSys/dist-sys-notes.pdf) — RPC, failure detectors, clocks.
- Kleppmann & Riccomini, *Designing Data-Intensive Applications*, 2nd ed., ch. 7 *Sharding* — hash partitioning, request routing.
- [gRPC Python](https://grpc.io/docs/languages/python/) · [FastAPI](https://fastapi.tiangolo.com/) · [uv in Docker](https://docs.astral.sh/uv/guides/integration/docker/)

---

<p align="center">Made with ☕ and 🛫 in Cluj-Napoca · <a href="https://github.com/PascalauAlex">@PascalauAlex</a></p>
