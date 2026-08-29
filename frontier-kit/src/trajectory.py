"""Structured agent-trajectory capture.

Deliverable #4 asks for trajectories that are "easy to follow from the agent
instructions through to the final result", showing "what the agent did and how
its tools responded", plus "the feedback that shaped its next step, plus any
retries or human checkpoints."

That maps to a specific event vocabulary, implemented below:

    run_start        + the full agent instructions that shaped this run
    step             plan / act / verify
    tool_call        what the agent asked a tool to do
    tool_result      how the tool responded  <- the half people forget to log
    feedback         the observation that shaped the next step
    retry            an explicit retry, with the reason
    human_checkpoint a human approval decision (Rule Book 4/5)
    note             free-form rationale
    run_end          outcome + totals

Capturing these as a side effect of running is the only way for them to be
honest and complete; reconstructing them afterwards is slower and less credible.

Format: one JSON object per line (JSONL), append-only, one file per run.
"""
from __future__ import annotations

import json
import time
import uuid
from pathlib import Path
from typing import Any

TRAJECTORY_DIR = Path(__file__).resolve().parent.parent / "artifacts" / "trajectories"

# Keys whose values are redacted before they ever reach disk (Rule Book 8).
_SECRET_HINTS = ("key", "token", "secret", "password", "authorization", "credential")


def _redact(obj: Any) -> Any:
    """Strip anything that looks like a credential. Rule Book 8."""
    if isinstance(obj, dict):
        return {
            k: ("<redacted>" if any(h in k.lower() for h in _SECRET_HINTS) else _redact(v))
            for k, v in obj.items()
        }
    if isinstance(obj, list):
        return [_redact(v) for v in obj]
    return obj


class TrajectoryLogger:
    """Append-only JSONL recorder for one agent run."""

    def __init__(
        self,
        agent: str,
        task_id: str,
        config: dict | None = None,
        instructions: str = "",
        tools: list[str] | None = None,
    ):
        TRAJECTORY_DIR.mkdir(parents=True, exist_ok=True)
        self.run_id = uuid.uuid4().hex[:12]
        self.agent = agent
        self.task_id = task_id
        self.path = TRAJECTORY_DIR / f"{agent}__{task_id}__{self.run_id}.jsonl"
        self._step = 0
        self._t0 = time.perf_counter()
        self._tokens = 0
        self._cost = 0.0
        self._fh = self.path.open("w", encoding="utf-8")
        # The instructions go first so the file reads top-to-bottom from what
        # shaped the agent through to the result.
        self._emit(
            "run_start",
            {
                "config": _redact(config or {}),
                "agent_instructions": instructions,
                "tools_available": tools or [],
            },
        )

    def _emit(self, kind: str, payload: dict[str, Any]) -> None:
        record = {
            "run_id": self.run_id,
            "agent": self.agent,
            "task_id": self.task_id,
            "step": self._step,
            "kind": kind,
            "t_ms": round((time.perf_counter() - self._t0) * 1000, 2),
            **_redact(payload),
        }
        self._fh.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
        self._fh.flush()

    # --- agent reasoning -------------------------------------------------
    def step(self, phase: str, prompt: str = "", response: str = "", **extra: Any) -> None:
        """One agent step. `phase` is plan / act / verify / repair."""
        self._step += 1
        self._emit("step", {"phase": phase, "prompt": prompt, "response": response, **extra})

    # --- tool use --------------------------------------------------------
    def tool_call(self, tool: str, args: dict | None = None, **extra: Any) -> None:
        self._step += 1
        self._emit("tool_call", {"tool": tool, "args": args or {}, **extra})

    def tool_result(self, tool: str, result: Any, ok: bool = True, **extra: Any) -> None:
        """How the tool responded. Log this even when it succeeds."""
        self._emit("tool_result", {"tool": tool, "result": result, "ok": ok, **extra})

    # --- what shaped the next decision -----------------------------------
    def feedback(self, source: str, message: str, **extra: Any) -> None:
        """The observation that changed what the agent did next."""
        self._emit("feedback", {"source": source, "message": message, **extra})

    def retry(self, reason: str, attempt: int, **extra: Any) -> None:
        self._emit("retry", {"reason": reason, "attempt": attempt, **extra})

    def human_checkpoint(self, action: str, decision: str, rationale: str, reviewer: str | None = None) -> None:
        """Rule Book 4/5: a human decision point, recorded for audit."""
        self._emit(
            "human_checkpoint",
            {"action": action, "decision": decision, "rationale": rationale, "reviewer": reviewer},
        )

    def note(self, message: str, **extra: Any) -> None:
        self._emit("note", {"message": message, **extra})

    # --- accounting ------------------------------------------------------
    def account(self, tokens: int = 0, cost_usd: float = 0.0) -> None:
        """Accumulate usage. The reproduction guide must report runtime and cost."""
        self._tokens += tokens
        self._cost += cost_usd

    @property
    def tokens(self) -> int:
        return self._tokens

    @property
    def cost_usd(self) -> float:
        return self._cost

    @property
    def elapsed_ms(self) -> float:
        return (time.perf_counter() - self._t0) * 1000

    def finish(self, success: bool, **extra: Any) -> None:
        if self._fh.closed:
            return
        self._emit(
            "run_end",
            {
                "success": success,
                "steps": self._step,
                "tokens": self._tokens,
                "cost_usd": round(self._cost, 6),
                "elapsed_ms": round(self.elapsed_ms, 2),
                **extra,
            },
        )
        self._fh.close()

    def __enter__(self) -> "TrajectoryLogger":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if not self._fh.closed:
            self.finish(success=exc_type is None, error=repr(exc) if exc else None)


def load_instructions(name: str) -> str:
    """Read an agent's instruction file so it lands in the trajectory."""
    path = Path(__file__).resolve().parent.parent / "prompts" / f"{name}.md"
    return path.read_text(encoding="utf-8") if path.exists() else ""
