"""Single source of truth for run configuration.

Every knob that can change a result lives here so the write-up can state
exactly what produced a number.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class Config:
    seed: int = int(os.getenv("SEED", "1729"))
    temperature: float = float(os.getenv("TEMPERATURE", "0"))
    model: str = os.getenv("AGENT_MODEL", "stub")
    max_steps: int = int(os.getenv("MAX_STEPS", "6"))
    timeout_s: float = float(os.getenv("TIMEOUT_S", "60"))

    def as_dict(self) -> dict:
        return asdict(self)


CONFIG = Config()
