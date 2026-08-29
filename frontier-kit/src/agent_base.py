"""The contract both the baseline and the advanced agent must satisfy.

Keeping one interface is what makes the baseline-vs-advanced comparison
meaningful: the harness is identical, so any measured delta is attributable to
the agent, not to the scaffolding around it.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from .trajectory import TrajectoryLogger


@dataclass
class TaskResult:
    task_id: str
    success: bool
    output: Any = None
    steps: int = 0
    latency_ms: float = 0.0
    tokens: int = 0
    cost_usd: float = 0.0
    human_time_s: float = 0.0  # human review/intervention time, not runtime
    error: str | None = None
    trajectory_path: str | None = None
    meta: dict = field(default_factory=dict)


class Agent(ABC):
    """Base agent. Subclasses implement `solve`."""

    name: str = "agent"
    instructions_file: str = ""

    def __init__(self, config: dict | None = None):
        self.config = config or {}

    @abstractmethod
    def solve(self, task: dict, log: TrajectoryLogger) -> TaskResult:
        """Attempt one task. Must record its reasoning steps via `log`."""
        raise NotImplementedError
