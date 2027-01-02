from dataclasses import dataclass


@dataclass(frozen=True, order=True)
class Token:
    """Fencing token: compared first by epoch, then by counter (field order matters)."""
    epoch: int
    counter: int

    def __str__(self) -> str:
        return f"T {self.epoch}.{self.counter}"