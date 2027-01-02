import os
from dataclasses import dataclass
from pathlib import Path

SRC_DIRECTORY = Path(__file__).resolve().parent


@dataclass(frozen=True)
class GatewayConfig:
    membership_address: str      # Registry MembershipService
    airports_file: Path
    rpc_timeout: float           # deadline for every call to a tower
    virtual_nodes: int
    reconnect_delay: float       # wait before reopening WatchMembership


def load_config() -> GatewayConfig:
    return GatewayConfig(
        membership_address=os.getenv("MEMBERSHIP_ADDRESS", "localhost:50052"),
        airports_file=Path(os.getenv("AIRPORTS_FILE", str(SRC_DIRECTORY / "airports.json"))),
        rpc_timeout=float(os.getenv("RPC_TIMEOUT", "1.0")),
        virtual_nodes=int(os.getenv("VIRTUAL_NODES", "16")),
        reconnect_delay=float(os.getenv("RECONNECT_DELAY", "1.0")),
    )
