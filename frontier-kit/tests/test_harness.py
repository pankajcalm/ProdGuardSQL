"""Tests for the harness itself.

If the harness is wrong, every number in the submission is wrong. These run
without credentials so they work in a clean clone.
"""
from __future__ import annotations

import json

import pytest

from evals.runner import load_tasks, run
from src.advanced import AdvancedAgent
from src.baseline import BaselineAgent
from src.metrics import p95_latency_ms, primary_outcome, summarize
from src.agent_base import TaskResult
from src.trajectory import TrajectoryLogger


def _r(task_id: str, success: bool, latency: float = 1.0, steps: int = 1) -> TaskResult:
    return TaskResult(task_id=task_id, success=success, latency_ms=latency, steps=steps)


class TestMetrics:
    def test_primary_outcome_empty_is_zero_not_crash(self):
        assert primary_outcome([]) == 0.0

    def test_primary_outcome_counts_correctly(self):
        assert primary_outcome([_r("a", True), _r("b", False)]) == 0.5

    def test_p95_single_element(self):
        assert p95_latency_ms([_r("a", True, latency=42.0)]) == 42.0

    def test_p95_picks_high_end(self):
        rs = [_r(str(i), True, latency=float(i)) for i in range(100)]
        assert p95_latency_ms(rs) >= 94.0

    def test_summarize_lists_failures(self):
        s = summarize([_r("ok", True), _r("bad", False)])
        assert s["failures"] == ["bad"]
        assert s["n_cases"] == 2


class TestTrajectory:
    def test_writes_valid_jsonl(self, tmp_path, monkeypatch):
        monkeypatch.setattr("src.trajectory.TRAJECTORY_DIR", tmp_path)
        log = TrajectoryLogger("test", "task_1", {"seed": 1})
        log.step("act", prompt="p", response="OK")
        log.note("a note")
        log.finish(success=True)

        lines = log.path.read_text(encoding="utf-8").strip().split("\n")
        records = [json.loads(line) for line in lines]
        assert records[0]["kind"] == "run_start"
        assert records[-1]["kind"] == "run_end"
        assert any(r["kind"] == "step" and r["phase"] == "act" for r in records)

    def test_context_manager_closes_on_exception(self, tmp_path, monkeypatch):
        monkeypatch.setattr("src.trajectory.TRAJECTORY_DIR", tmp_path)
        with pytest.raises(ValueError):
            with TrajectoryLogger("test", "task_2") as log:
                log.step("act")
                raise ValueError("boom")
        records = [json.loads(l) for l in log.path.read_text().strip().split("\n")]
        assert records[-1]["kind"] == "run_end"
        assert records[-1]["success"] is False


class TestAgents:
    """Both agents must satisfy the same contract."""

    @pytest.mark.parametrize("cls", [BaselineAgent, AdvancedAgent])
    def test_returns_taskresult(self, cls, tmp_path, monkeypatch):
        monkeypatch.setattr("src.trajectory.TRAJECTORY_DIR", tmp_path)
        agent = cls(config={"seed": 1729})
        with TrajectoryLogger(agent.name, "t") as log:
            result = agent.solve({"id": "t", "prompt": "do a thing"}, log)
        assert isinstance(result, TaskResult)
        assert result.task_id == "t"
        assert result.steps >= 1

    def test_advanced_does_more_work_than_baseline(self, tmp_path, monkeypatch):
        """The improvement must be structural, not cosmetic."""
        monkeypatch.setattr("src.trajectory.TRAJECTORY_DIR", tmp_path)
        task = {"id": "edge_x", "prompt": "handle an edge case failure"}
        with TrajectoryLogger("baseline", "edge_x") as log:
            b = BaselineAgent({"seed": 1729}).solve(task, log)
        with TrajectoryLogger("advanced", "edge_x") as log:
            a = AdvancedAgent({"seed": 1729}).solve(task, log)
        assert a.steps > b.steps


class TestDeterminism:
    def test_same_seed_same_result(self, tmp_path, monkeypatch):
        monkeypatch.setattr("src.trajectory.TRAJECTORY_DIR", tmp_path)
        task = {"id": "d", "prompt": "deterministic check"}
        outs = []
        for _ in range(3):
            with TrajectoryLogger("baseline", "d") as log:
                outs.append(BaselineAgent({"seed": 1729}).solve(task, log).output)
        assert len(set(outs)) == 1, "Runs are not reproducible; judges cannot verify."


class TestTaskSet:
    def test_cases_load_and_have_required_fields(self):
        tasks = load_tasks("evals/tasks.yaml")
        assert tasks, "Task set is empty"
        for t in tasks:
            assert "id" in t and "prompt" in t

    def test_task_ids_unique(self):
        ids = [t["id"] for t in load_tasks("evals/tasks.yaml")]
        assert len(ids) == len(set(ids))

    def test_suite_is_adversarial_not_happy_path_only(self):
        """A happy-path-only suite proves the agent can write a happy path."""
        cats = {t.get("category") for t in load_tasks("evals/tasks.yaml")}
        assert "edge_case" in cats, "No edge cases — suite is decorative"
        assert "failure_mode" in cats, "No failure modes — suite is decorative"


class TestSubmissionRequirements:
    """Tests that guard the explicit Submission Package requirements.

    These fail loudly if a refactor silently drops something the rules require.
    """

    def test_agent_instructions_land_in_trajectory(self, tmp_path, monkeypatch):
        """'including the instructions that shape each agent'"""
        monkeypatch.setattr("src.trajectory.TRAJECTORY_DIR", tmp_path)
        log = TrajectoryLogger("baseline", "t", {}, instructions="AGENT RULES HERE")
        log.finish(success=True)
        first = json.loads(log.path.read_text().split("\n")[0])
        assert first["agent_instructions"] == "AGENT RULES HERE"

    def test_tool_results_are_logged_not_just_calls(self, tmp_path, monkeypatch):
        """'Show what the agent did and how its tools responded'"""
        monkeypatch.setattr("src.trajectory.TRAJECTORY_DIR", tmp_path)
        with TrajectoryLogger("advanced", "t") as log:
            AdvancedAgent({"seed": 1729}).solve(
                {"id": "t", "prompt": "handle an edge case failure"}, log
            )
        kinds = [json.loads(l)["kind"] for l in log.path.read_text().strip().split("\n")]
        assert "tool_call" in kinds
        assert "tool_result" in kinds, "Tool responses missing from trajectory"

    def test_retries_and_feedback_are_captured(self, tmp_path, monkeypatch):
        """'the feedback that shaped its next step, plus any retries'"""
        monkeypatch.setattr("src.trajectory.TRAJECTORY_DIR", tmp_path)
        with TrajectoryLogger("advanced", "t") as log:
            AdvancedAgent({"seed": 1729}).solve(
                {"id": "t", "prompt": "handle an edge case failure"}, log
            )
        kinds = [json.loads(l)["kind"] for l in log.path.read_text().strip().split("\n")]
        assert "feedback" in kinds
        assert "retry" in kinds

    def test_prompt_files_exist_for_every_agent(self):
        """Instructions must be versioned files, not inlined strings."""
        from pathlib import Path
        for name in ("baseline", "advanced"):
            assert Path(f"prompts/{name}.md").exists(), f"prompts/{name}.md missing"

    def test_cost_and_tokens_are_tracked(self, tmp_path, monkeypatch):
        """Reproduction guide requires approximate runtime and cost."""
        monkeypatch.setattr("src.trajectory.TRAJECTORY_DIR", tmp_path)
        with TrajectoryLogger("baseline", "t") as log:
            r = BaselineAgent({"seed": 1729}).solve({"id": "t", "prompt": "x"}, log)
        assert r.tokens > 0, "Token accounting not wired up"
        assert r.cost_usd >= 0.0


class TestRuleBookCompliance:
    def test_credentials_are_redacted_from_trajectories(self, tmp_path, monkeypatch):
        """Rule Book 8: keep credentials outside the submission."""
        monkeypatch.setattr("src.trajectory.TRAJECTORY_DIR", tmp_path)
        log = TrajectoryLogger("t", "t", {"api_key": "sk-SECRET123", "seed": 1})
        log.note("done", authorization="Bearer SECRET")
        log.finish(success=True)
        raw = log.path.read_text()
        assert "sk-SECRET123" not in raw
        assert "SECRET" not in raw
        assert "<redacted>" in raw

    def test_consequential_actions_fail_closed(self, tmp_path, monkeypatch):
        """Rule Book 4: nothing consequential executes without approval."""
        from src.approval import request_approval
        monkeypatch.delenv("ALLOW_LIVE_ACTIONS", raising=False)
        monkeypatch.setattr("src.trajectory.TRAJECTORY_DIR", tmp_path)
        with TrajectoryLogger("t", "t") as log:
            res = request_approval("send email", impact="contacts a real person", log=log)
        assert not res.may_execute
        assert res.decision.value == "simulated"

    def test_live_action_denied_without_named_reviewer(self, monkeypatch):
        """Rule Book 5: a qualified human reviewer must be identified."""
        from src.approval import request_approval
        monkeypatch.setenv("ALLOW_LIVE_ACTIONS", "1")
        monkeypatch.delenv("REVIEWER_NAME", raising=False)
        res = request_approval("delete records", impact="irreversible")
        assert not res.may_execute
        assert res.decision.value == "denied"

    def test_human_checkpoints_appear_in_trajectory(self, tmp_path, monkeypatch):
        from src.approval import request_approval
        monkeypatch.setattr("src.trajectory.TRAJECTORY_DIR", tmp_path)
        with TrajectoryLogger("t", "t") as log:
            request_approval("publish", impact="public", log=log)
        kinds = [json.loads(l)["kind"] for l in log.path.read_text().strip().split("\n")]
        assert "human_checkpoint" in kinds


class TestEvaluationDesign:
    """Guards the evaluation requirements stated in the problem PDF."""

    def test_at_least_ten_cases(self):
        """'Ten or more cases is a good target when the task allows it.'"""
        cases = load_tasks("evals/tasks.yaml")
        assert len(cases) >= 10, f"Only {len(cases)} cases; the brief asks for 10+"

    def test_exactly_one_challenging_case(self):
        """'Include one challenging case and explain what it revealed.'"""
        cases = load_tasks("evals/tasks.yaml")
        flagged = [c for c in cases if c.get("challenging")]
        assert len(flagged) == 1, f"Expected exactly 1 challenging case, found {len(flagged)}"

    def test_primary_metric_is_declared(self):
        import yaml
        with open("evals/tasks.yaml") as fh:
            spec = yaml.safe_load(fh)
        assert spec.get("primary_metric"), "No primary metric declared"
        assert spec.get("good_result_definition"), \
            "Define what a good result looks like BEFORE evaluating"

    def test_summary_exposes_prescribed_rows(self):
        """The three rows the brief's comparison table requires."""
        s = summarize([_r("a", True), _r("b", False)])
        for key in ("primary_outcome", "human_time_per_task_s", "cost_per_task_usd"):
            assert key in s, f"Missing prescribed metric row: {key}"
