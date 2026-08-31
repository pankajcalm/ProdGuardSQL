"""ProdGuard runner — parse, deterministic rules, contract check, sandbox
evidence, one analysis agent, human approval gate, PASS/WARN/BLOCK policy.

Sandbox evidence is read from the committed, hash-verified live validation run
rather than re-executing containers. Execution already happened once, under
explicit human authorization, and its evidence is immutable. Re-running would
consume another authorization for evidence that already exists.

The human approval gate is recorded per case from that authorization: no SQL is
executed by this program.

ProdGuard runs under the SAME locked parameters as the baseline, including
max_output_tokens=1200. If it truncates, that is preserved and reported
identically as INVALID_OUTPUT.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "evaluation"))

import model_client as mc  # noqa: E402
from prodguard import parser as P, rules as R, agent as A, report as RP  # noqa: E402
from prodguard import verifier as V  # noqa: E402

CASE_IDS = [f"case_{n:02d}" for n in range(1, 13)]
STATIC_ONLY = {"case_03", "case_04", "case_05"}
LIVE_RUN = "run-95357ffd783044649bd5add635e6d223"
LIVE_ROOT = REPO / "artifacts" / "results" / "r4d-runtime-validation" / LIVE_RUN

APPROVAL = {
    "decision": "APPROVED",
    "rationale": (
        "Human authorized exactly one disposable synthetic SQL Server container "
        "for corpus validation (phrase: APPROVE ONE SQL VALIDATION CONTAINER)."
    ),
    "reviewer": "human operator (local supervisor session)",
    "timestamp": "2026-08-31T11:29:46Z",
}


def load_sandbox_evidence(case_id: str) -> dict | None:
    """Read committed live evidence for a case. Returns None if absent."""
    case_dir = LIVE_ROOT / "cases" / case_id
    rv_path = case_dir / "runtime_validation.json"
    if not rv_path.is_file():
        return None
    rv = json.loads(rv_path.read_text(encoding="utf-8"))
    diff1 = json.loads((case_dir / "state_diff_1.json").read_text(encoding="utf-8"))
    idem = json.loads((case_dir / "idempotency.json").read_text(encoding="utf-8"))
    relative = (
        f"artifacts/results/r4d-runtime-validation/{LIVE_RUN}/cases/{case_id}"
    )
    # Declared postconditions that did not hold after the first run. This is how
    # a compositional failure becomes visible: every statement succeeds, yet the
    # combined end state violates the contract.
    failed_post = []
    conditions = case_dir / "conditions"
    if conditions.is_dir():
        for cond_path in sorted(conditions.glob("first_postcondition-*.json")):
            cond = json.loads(cond_path.read_text(encoding="utf-8"))
            if cond.get("comparison_status") != "MATCHED":
                failed_post.append(
                    {
                        "condition_id": cond.get("condition_id"),
                        "expected_value": cond.get("expected_value"),
                        "observed_value": cond.get("observed_value"),
                    }
                )
    return {
        "runtime_classification": rv.get("runtime_classification"),
        "first_run_rows_changed": diff1.get("total_changed_rows"),
        "first_run_state_changed": diff1.get("state_changed"),
        "second_run_state_changed": idem.get("observed_second_run_state_change"),
        "idempotency_result": idem.get("idempotency_result"),
        "first_run_sql_error": bool(rv.get("first_run_sql_error_record")),
        "second_run_sql_error": bool(rv.get("second_run_sql_error_record")),
        "sql_server_version": rv.get("sql_server_version"),
        "observed_effect": (
            f"first run changed {diff1.get('total_changed_rows')} row(s); "
            f"second run state changed = {idem.get('observed_second_run_state_change')}"
            + ("; SQL error observed on both runs" if rv.get("first_run_sql_error_record") else "")
        ),
        "failed_postconditions": failed_post,
        "artifact_path": f"{relative}/runtime_validation.json",
        "verifier_result": "confirmed" if rv.get("runtime_classification") == "MATCHED" else "refuted",
    }


def parse_agent_json(text: str) -> tuple[dict | None, str | None]:
    """Strict parse. Never salvage partial JSON, never re-prompt."""
    if not text or not text.strip():
        return None, "empty response"
    stripped = text.strip()
    fence = re.match(r"^```(?:json)?\s*(.*?)\s*```$", stripped, re.DOTALL)
    if fence:
        stripped = fence.group(1).strip()
    if not stripped.startswith("{"):
        start, end = stripped.find("{"), stripped.rfind("}")
        if start == -1 or end == -1 or end <= start:
            return None, "no JSON object found"
        stripped = stripped[start : end + 1]
    try:
        value = json.loads(stripped)
    except json.JSONDecodeError as exc:
        return None, f"invalid JSON: {exc}"
    if not isinstance(value, dict):
        return None, "top-level JSON value is not an object"
    return value, None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=mc.EVALUATION_RUNS)
    ap.add_argument("--out", default="artifacts/results/evaluation")
    ap.add_argument("--reports", default="artifacts/results/prodguard_reports")
    args = ap.parse_args()

    frozen = mc.frozen_root()
    out_dir = REPO / args.out
    out_dir.mkdir(parents=True, exist_ok=True)

    ledger = mc.BudgetLedger()
    results = []
    sandbox_seconds = 0.0

    for run_index in range(1, args.runs + 1):
        for case_id in CASE_IDS:
            started = time.time()
            sql = (frozen / "cases" / f"{case_id}.sql").read_text(encoding="utf-8")
            contract = R.load_contract(frozen / "contracts" / f"{case_id}.yaml")

            parsed = P.parse(sql)
            signals = [s.as_dict() for s in R.evaluate(parsed, contract)]

            sandbox_required = case_id not in STATIC_ONLY
            evidence = load_sandbox_evidence(case_id) if sandbox_required else None
            # Execution evidence outranks deterministic signals; append the
            # verifier's findings before any disposition is decided.
            signals += [
                s.as_dict()
                for s in V.verify(contract, evidence, len(parsed.dml_nodes()))
            ]

            prompt = A.build_agent_prompt(case_id, sql, contract, signals, evidence)
            call = mc.call_model(prompt, ledger, label=f"prodguard/{case_id}/run{run_index}")

            agent_output, agent_error = (
                parse_agent_json(call.get("output_text", "")) if call["ok"] else (None, "call failed")
            )
            agent_invalid = agent_output is None

            disposition, rationale = RP.decide_disposition(
                signals, agent_output, agent_invalid, sandbox_required, evidence
            )
            findings = RP.build_findings(
                case_id, signals, disposition, evidence, APPROVAL if sandbox_required else None
            )

            record = {
                "system": "prodguard",
                "case_id": case_id,
                "run": run_index,
                "final_disposition": disposition,
                "rationale": rationale,
                "findings": findings,
                "human_checkpoint": APPROVAL if sandbox_required else None,
                "sandbox_evidence": evidence,
                "agent": (
                    {
                        "invalid_output": True,
                        "error": agent_error,
                        "raw_output": call.get("output_text"),
                    }
                    if agent_invalid
                    else {
                        "invalid_output": False,
                        "final_disposition": agent_output.get("final_disposition"),
                        "reasoning": agent_output.get("reasoning"),
                        "critical_defect_types": agent_output.get("critical_defect_types", []),
                    }
                ),
                "agent_invalid_output": agent_invalid,
                "ok": call["ok"],
                "usage": call.get("usage"),
                "response_id": call.get("response_id"),
                "returned_response_model": call.get("returned_response_model"),
                "prompt_sha256": call.get("prompt_sha256"),
                "parameter_sha256": call.get("parameter_sha256"),
                "error": call.get("error"),
            }
            elapsed = time.time() - started
            sandbox_seconds += elapsed
            results.append(record)

            if run_index == 1:
                RP.write_reports(REPO / args.reports, record)

            print(
                f"run {run_index} {case_id}: {disposition}"
                + (" [agent INVALID_OUTPUT]" if agent_invalid else "")
                + f" (calls={ledger.calls})",
                flush=True,
            )

    payload = {
        "system": "prodguard",
        "runs": args.runs,
        "parameter_record": mc.parameter_record(),
        "parameter_sha256": mc.parameter_sha256(),
        "sandbox_evidence_run": LIVE_RUN,
        "sandbox_note": (
            "Sandbox evidence is read from the committed, hash-verified live "
            "validation run executed under explicit human authorization. No SQL "
            "is executed by this program."
        ),
        "wall_clock_seconds": round(sandbox_seconds, 3),
        "budget": ledger.as_dict(),
        "results": results,
    }
    (out_dir / "prodguard_results.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"\nwrote {out_dir / 'prodguard_results.json'}")
    print(json.dumps(ledger.as_dict(), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
