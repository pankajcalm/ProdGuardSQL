"""Metric definitions.

The brief prescribes the comparison table:

    METRIC              | SIMPLE BASELINE | AGENT SOLUTION | CHANGE
    Primary outcome     |                 |                |
    Human time per task |                 |                |
    Cost per task       |                 |                |

"Choose one primary metric that reflects what success means to the user."
So `primary_outcome` is deliberately pluggable: set PRIMARY_METRIC to whatever
success means for YOUR user, and everything downstream follows.

Defined in one place so "improvement" means the same thing in the code, the
report and the video.
"""
from __future__ import annotations

import statistics
from typing import Sequence

from .agent_base import TaskResult

# ---------------------------------------------------------------------------
# Set this to the metric that reflects success for your intended user.
# Examples: "tests_passing", "ranking_correlation", "discrepancies_found",
#           "calibration_error", "fields_correct".
PRIMARY_METRIC = "success_rate"
PRIMARY_METRIC_HIGHER_IS_BETTER = True
# ---------------------------------------------------------------------------


def primary_outcome(results: Sequence[TaskResult]) -> float:
    """The one number that matters to the user.

    Default is plain success rate. Override for your problem -- e.g. mean score
    against a human-graded rubric, or rank correlation with expert ordering.
    """
    if not results:
        return 0.0
    return sum(1 for r in results if r.success) / len(results)


def human_time_per_task_s(results: Sequence[TaskResult]) -> float:
    """Human minutes the user still spends per task.

    This is NOT wall-clock runtime. It is the time a person spends reviewing,
    correcting or intervening. Record it via TaskResult.human_time_s -- for the
    baseline this is often the whole manual process.
    """
    if not results:
        return 0.0
    return statistics.fmean(r.human_time_s for r in results)


def cost_per_task_usd(results: Sequence[TaskResult]) -> float:
    if not results:
        return 0.0
    return statistics.fmean(r.cost_usd for r in results)


# --- supporting diagnostics (not the headline table) -----------------------

def mean_latency_ms(results: Sequence[TaskResult]) -> float:
    if not results:
        return 0.0
    return statistics.fmean(r.latency_ms for r in results)


def p95_latency_ms(results: Sequence[TaskResult]) -> float:
    if not results:
        return 0.0
    ordered = sorted(r.latency_ms for r in results)
    idx = min(len(ordered) - 1, int(round(0.95 * (len(ordered) - 1))))
    return ordered[idx]


def mean_steps(results: Sequence[TaskResult]) -> float:
    if not results:
        return 0.0
    return statistics.fmean(r.steps for r in results)


def total_tokens(results: Sequence[TaskResult]) -> int:
    return sum(r.tokens for r in results)


def summarize(results: Sequence[TaskResult]) -> dict:
    return {
        "n_cases": len(results),
        # the three prescribed rows
        "primary_outcome": round(primary_outcome(results), 4),
        "primary_metric_name": PRIMARY_METRIC,
        "human_time_per_task_s": round(human_time_per_task_s(results), 2),
        "cost_per_task_usd": round(cost_per_task_usd(results), 6),
        # diagnostics
        "mean_latency_ms": round(mean_latency_ms(results), 2),
        "p95_latency_ms": round(p95_latency_ms(results), 2),
        "mean_steps": round(mean_steps(results), 2),
        "total_tokens": total_tokens(results),
        "total_cost_usd": round(sum(r.cost_usd for r in results), 6),
        "failures": [r.task_id for r in results if not r.success],
    }
