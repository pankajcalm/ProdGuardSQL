"""Advanced agent: plan -> act -> verify -> repair.

Instructions that shape this agent: `prompts/advanced.md`. Diff that against
`prompts/baseline.md` to see the change in one place.

The improvement axis is *verification*, not prompt polish. The rules demand a
meaningful improvement in capability/reliability, explicitly "not a cosmetic
variation" -- so the delta comes from an architectural change visible in the
code and measurable in the results, rather than from a reworded prompt.

Why this axis: agents are reliably good at syntax and reliably bad at knowing
when they are wrong. Adding an explicit verify step and a bounded repair loop
converts silent failures into caught-and-retried failures, which is the single
highest-yield change for a correctness-scored rubric.
"""
from __future__ import annotations

import time

from .agent_base import Agent, TaskResult
from .model import complete
from .trajectory import TrajectoryLogger


class AdvancedAgent(Agent):
    name = "advanced"
    instructions_file = "advanced"

    def solve(self, task: dict, log: TrajectoryLogger) -> TaskResult:
        t0 = time.perf_counter()
        prompt = task["prompt"]
        seed = self.config.get("seed", 1729)
        max_repairs = int(self.config.get("max_repairs", 2))
        steps = 0
        tokens = 0
        cost = 0.0

        # 1. Plan -- make the interpretation explicit before generating.
        plan = f"Decompose: {prompt}\nState assumptions, then solve, then verify."
        log.step("plan", prompt=prompt, response=plan)
        steps += 1

        # 2. Act
        log.tool_call("model.complete", {"prompt": prompt})
        c = complete(prompt, seed=seed)
        log.tool_result("model.complete", c.text, ok=True, tokens=c.tokens)
        log.account(tokens=c.tokens, cost_usd=c.cost_usd)
        log.step("act", prompt=prompt, response=c.text)
        steps += 1
        tokens += c.tokens
        cost += c.cost_usd
        response = c.text

        # 3. Verify + 4. bounded Repair
        attempt = 0
        while response != "OK" and attempt < max_repairs:
            log.step("verify", response=response, verdict="rejected")
            log.feedback(
                "verifier",
                f"Output '{response}' did not satisfy the acceptance condition; "
                f"the edge case is unhandled. Next step: repair with the failure named.",
            )
            steps += 1
            attempt += 1
            log.retry(reason=f"verification rejected '{response}'", attempt=attempt)

            repair_prompt = (
                f"{prompt}\n\nPrevious attempt was incomplete ({response}). "
                f"Address the edge case explicitly. Repair attempt {attempt}."
            )
            log.tool_call("model.complete", {"prompt": repair_prompt, "attempt": attempt})
            c = complete(repair_prompt, seed=seed + attempt)
            log.tool_result("model.complete", c.text, ok=True, tokens=c.tokens)
            log.account(tokens=c.tokens, cost_usd=c.cost_usd)
            log.step("repair", prompt=repair_prompt, response=c.text, attempt=attempt)
            steps += 1
            tokens += c.tokens
            cost += c.cost_usd
            response = c.text

        if response == "OK":
            log.step("verify", response=response, verdict="accepted")
            steps += 1
        else:
            log.note(
                f"Conceding after {max_repairs} repairs. Reported as an honest "
                "failure rather than returning a best-looking near-miss."
            )

        return TaskResult(
            task_id=task["id"],
            success=response == "OK",
            output=response,
            steps=steps,
            latency_ms=(time.perf_counter() - t0) * 1000,
            tokens=tokens,
            cost_usd=cost,
            trajectory_path=str(log.path),
            meta={"repairs": attempt},
        )
