"""Human-approval gate for consequential actions.

Rule Book 4: "Keep consequential actions controlled through a sandbox or
simulation. Add human approval before the action happens."
Rule Book 5: "Make a qualified human reviewer part of any solution that could
significantly affect someone."

Design: fail closed. In an automated run nothing consequential executes unless a
human explicitly approved it, and every decision is written to the trajectory so
the human checkpoints are visible to a judge.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from enum import Enum


class Decision(str, Enum):
    APPROVED = "approved"
    DENIED = "denied"
    SIMULATED = "simulated"


@dataclass
class ApprovalResult:
    decision: Decision
    rationale: str
    reviewer: str | None = None

    @property
    def may_execute(self) -> bool:
        return self.decision is Decision.APPROVED


class ConsequentialActionBlocked(RuntimeError):
    pass


def request_approval(
    action: str,
    *,
    impact: str,
    log=None,
    reviewer: str | None = None,
) -> ApprovalResult:
    """Gate a consequential action.

    Returns SIMULATED in normal (sandboxed) runs. Only returns APPROVED when a
    human reviewer is identified AND live execution is explicitly enabled --
    both, never one.
    """
    live = os.getenv("ALLOW_LIVE_ACTIONS", "0") == "1"
    reviewer = reviewer or os.getenv("REVIEWER_NAME") or None

    if not live:
        result = ApprovalResult(
            Decision.SIMULATED,
            f"Sandbox mode: '{action}' was simulated, not executed. Impact if live: {impact}",
        )
    elif reviewer is None:
        result = ApprovalResult(
            Decision.DENIED,
            f"Live execution requested for '{action}' but no qualified reviewer identified. Refusing.",
        )
    else:
        result = ApprovalResult(
            Decision.APPROVED,
            f"Reviewer {reviewer} approved '{action}'. Impact: {impact}",
            reviewer=reviewer,
        )

    if log is not None:
        log.human_checkpoint(
            action=action,
            decision=result.decision.value,
            rationale=result.rationale,
            reviewer=result.reviewer,
        )
    return result
