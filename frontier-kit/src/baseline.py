"""Baseline agent: single-shot, no verification.

Instructions that shape this agent: `prompts/baseline.md` (loaded at runtime and
written into every trajectory, so a judge sees what drove the behaviour).

This is deliberately the naive approach. The challenge requires a baseline AND
an advanced solution, and the baseline is only useful as a control if it is an
honest representation of the obvious thing a competent engineer would do first.
Do not sandbag it -- an artificially weak baseline inflates the measured
improvement and reads as dishonest to a judge who reads the code.
"""
from __future__ import annotations

import time

from .agent_base import Agent, TaskResult
from .model import complete
from .trajectory import TrajectoryLogger


class BaselineAgent(Agent):
    name = "baseline"
    instructions_file = "baseline"

    def solve(self, task: dict, log: TrajectoryLogger) -> TaskResult:
        t0 = time.perf_counter()
        prompt = task["prompt"]
        log.note("Single-shot strategy: one model call, output accepted as-is.")

        log.tool_call("model.complete", {"prompt": prompt})
        c = complete(prompt, seed=self.config.get("seed", 1729))
        log.tool_result("model.complete", c.text, ok=True, tokens=c.tokens)
        log.account(tokens=c.tokens, cost_usd=c.cost_usd)
        log.step("act", prompt=prompt, response=c.text)

        success = c.text == "OK"
        return TaskResult(
            task_id=task["id"],
            success=success,
            output=c.text,
            steps=1,
            latency_ms=(time.perf_counter() - t0) * 1000,
            tokens=c.tokens,
            cost_usd=c.cost_usd,
            trajectory_path=str(log.path),
        )
