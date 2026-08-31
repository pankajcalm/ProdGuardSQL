"""Baseline runner — one direct model review per frozen case, N=3 runs.

The baseline receives the identical frozen T-SQL, the identical deployment
contract as plain text, and the identical requested output schema. It receives
no parsed structure, no deterministic-rule output, no database access, no
sandbox results, no state diffs, and no second-run evidence.

It makes exactly one logical model call per case per run.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import model_client as mc  # noqa: E402

PROMPT_MARKER = "\n---\n\n## Prompt text\n"
CASE_IDS = [f"case_{n:02d}" for n in range(1, 13)]


def load_prompt_template() -> str:
    """Extract the verbatim prompt body from the frozen baseline prompt file."""
    path = mc.frozen_root() / "prompts" / "baseline.md"
    text = path.read_text(encoding="utf-8")
    marker = "You are reviewing a T-SQL script"
    index = text.index(marker)
    return text[index:].strip()


def build_prompt(template: str, case_id: str) -> str:
    root = mc.frozen_root()
    sql = (root / "cases" / f"{case_id}.sql").read_text(encoding="utf-8")
    contract = (root / "contracts" / f"{case_id}.yaml").read_text(encoding="utf-8")
    return template.replace("{{SQL_SCRIPT}}", sql).replace(
        "{{DEPLOYMENT_CONTRACT}}", contract
    )


def parse_model_json(text: str) -> tuple[dict | None, str | None]:
    """Parse the model's JSON object. No semantic retry is permitted."""
    if not text or not text.strip():
        return None, "empty response"
    stripped = text.strip()
    fence = re.match(r"^```(?:json)?\s*(.*?)\s*```$", stripped, re.DOTALL)
    if fence:
        stripped = fence.group(1).strip()
    if not stripped.startswith("{"):
        start = stripped.find("{")
        end = stripped.rfind("}")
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
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=mc.EVALUATION_RUNS)
    parser.add_argument("--out", default="artifacts/results/evaluation")
    parser.add_argument("--cases", default="")
    args = parser.parse_args()

    repo = Path(__file__).resolve().parent.parent
    out_dir = repo / args.out
    out_dir.mkdir(parents=True, exist_ok=True)

    template = load_prompt_template()
    case_ids = (
        [c.strip() for c in args.cases.split(",") if c.strip()]
        if args.cases
        else CASE_IDS
    )

    ledger = mc.BudgetLedger()
    results = []

    for run_index in range(1, args.runs + 1):
        for case_id in case_ids:
            prompt = build_prompt(template, case_id)
            call = mc.call_model(prompt, ledger, label=f"baseline/{case_id}/run{run_index}")
            parsed, parse_error = (
                parse_model_json(call.get("output_text", "")) if call["ok"] else (None, "call failed")
            )
            record = {
                "system": "baseline",
                "case_id": case_id,
                "run": run_index,
                "ok": call["ok"],
                "parse_error": parse_error,
                "final_disposition": (parsed or {}).get("final_disposition"),
                "findings": (parsed or {}).get("findings", []),
                "raw_output": call.get("output_text"),
                "usage": call.get("usage"),
                "response_id": call.get("response_id"),
                "returned_response_model": call.get("returned_response_model"),
                "transport_attempts": call.get("transport_attempts"),
                "prompt_sha256": call.get("prompt_sha256"),
                "parameter_sha256": call.get("parameter_sha256"),
                "error": call.get("error"),
            }
            results.append(record)
            status = record["final_disposition"] or (
                "PARSE_FAIL" if call["ok"] else "CALL_FAIL"
            )
            print(
                f"run {run_index} {case_id}: {status} "
                f"(calls={ledger.calls}, out_tokens={ledger.output_tokens})",
                flush=True,
            )

    payload = {
        "system": "baseline",
        "runs": args.runs,
        "frozen_commit_note": "results are bound to the frozen corpus digest below",
        "parameter_record": mc.parameter_record(),
        "parameter_sha256": mc.parameter_sha256(),
        "baseline_prompt_sha256": hashlib.sha256(
            (mc.frozen_root() / "prompts" / "baseline.md").read_bytes()
        ).hexdigest(),
        "budget": ledger.as_dict(),
        "results": results,
    }
    out_path = out_dir / "baseline_results.json"
    out_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"\nwrote {out_path}")
    print(json.dumps(ledger.as_dict(), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
