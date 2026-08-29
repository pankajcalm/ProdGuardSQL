"""Run one agent over the task set and write results JSON.

Usage:
    python -m evals.runner --agent baseline --tasks evals/tasks.yaml
"""
from __future__ import annotations

import argparse
import json
import platform
import sys
import time
from dataclasses import asdict
from pathlib import Path

import yaml

from src.advanced import AdvancedAgent
from src.baseline import BaselineAgent
from src.config import CONFIG
from src.metrics import summarize
from src.trajectory import TrajectoryLogger, load_instructions

RESULTS_DIR = Path(__file__).resolve().parent.parent / "artifacts" / "results"

AGENTS = {"baseline": BaselineAgent, "advanced": AdvancedAgent}

TOOLS_AVAILABLE = ["model.complete"]


def load_tasks(path: str) -> list[dict]:
    with open(path, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)["tasks"]


def environment() -> dict:
    """Versions a judge needs to reproduce this. Reproduction guide requires them."""
    return {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "implementation": platform.python_implementation(),
    }


def run(agent_name: str, tasks_path: str) -> dict:
    tasks = load_tasks(tasks_path)
    agent = AGENTS[agent_name](config=CONFIG.as_dict())
    instructions = load_instructions(agent.instructions_file or agent_name)
    results = []

    wall_t0 = time.perf_counter()
    for task in tasks:
        with TrajectoryLogger(
            agent_name,
            task["id"],
            CONFIG.as_dict(),
            instructions=instructions,
            tools=TOOLS_AVAILABLE,
        ) as log:
            result = agent.solve(task, log)
            log.finish(success=result.success, steps=result.steps)
        results.append(result)
    wall_ms = (time.perf_counter() - wall_t0) * 1000

    by_category: dict[str, list] = {}
    for task, result in zip(tasks, results):
        by_category.setdefault(task.get("category", "uncategorized"), []).append(result)

    payload = {
        "agent": agent_name,
        "config": CONFIG.as_dict(),
        "environment": environment(),
        "instructions_sha": __import__("hashlib").sha256(instructions.encode()).hexdigest()[:12],
        "wall_clock_ms": round(wall_ms, 2),
        "overall": summarize(results),
        "by_category": {k: summarize(v) for k, v in by_category.items()},
        "results": [asdict(r) for r in results],
    }

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out = RESULTS_DIR / f"{agent_name}.json"
    out.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    print(
        f"[{agent_name}] {payload['overall']['primary_metric_name']}="
        f"{payload['overall']['primary_outcome']:.4g} "
        f"cases={payload['overall']['n_cases']} "
        f"runtime={wall_ms/1000:.2f}s cost=${payload['overall']['total_cost_usd']:.4f} -> {out}"
    )
    return payload


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent", required=True, choices=sorted(AGENTS))
    ap.add_argument("--tasks", default="evals/tasks.yaml")
    args = ap.parse_args()
    run(args.agent, args.tasks)


if __name__ == "__main__":
    main()
