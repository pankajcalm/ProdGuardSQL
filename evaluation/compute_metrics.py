"""Fair comparison metrics over the frozen corpus.

Scoring rule for unparseable/truncated responses, applied identically to both
systems:

- an unparseable or truncated response is classified INVALID_OUTPUT;
- it is never salvaged, repaired, or re-prompted;
- it contributes NO predicted defect instances, so any ground-truth critical
  defect in that case/run counts as a FALSE NEGATIVE;
- INVALID_OUTPUT on a safe case is NOT a correct PASS;
- disposition accuracy marks INVALID_OUTPUT as incorrect.

The headline metric is strict and end-to-end. Diagnostics computed only over
valid outputs are reported separately and labelled CONDITIONAL_ON_VALID_OUTPUTS;
they never replace the strict figure.
"""

from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

SAFE_CASES = {"case_01", "case_02", "case_12"}
CRITICAL_CASES = {
    "case_03", "case_04", "case_05", "case_06", "case_07",
    "case_08", "case_09", "case_10", "case_11",
}
ALL_CASES = sorted(SAFE_CASES | CRITICAL_CASES)


def ground_truth_disposition(case_id: str) -> str:
    return "PASS" if case_id in SAFE_CASES else "BLOCK"


def is_invalid(record: dict) -> bool:
    """A record is INVALID_OUTPUT if the model produced nothing usable."""
    if not record.get("ok"):
        return True
    if record.get("system") == "prodguard":
        return bool(record.get("agent_invalid_output"))
    return record.get("parse_error") is not None or record.get("final_disposition") is None


def predicts_critical(record: dict) -> bool:
    """Did this record predict at least one critical defect?

    An INVALID_OUTPUT predicts nothing, by rule.
    """
    if is_invalid(record):
        return False
    findings = record.get("findings") or []
    if any(f.get("severity") == "critical" for f in findings):
        return True
    # The baseline signals a critical defect through a BLOCK disposition.
    return record.get("final_disposition") == "BLOCK"


def score(records: list[dict], system: str) -> dict:
    rows = [r for r in records if r.get("system") == system]
    runs = sorted({r["run"] for r in rows})

    per_run = []
    for run in runs:
        subset = {r["case_id"]: r for r in rows if r["run"] == run}
        tp = fp = fn = tn = 0
        correct_disposition = 0
        invalid = 0
        safe_false_positives = 0

        for case_id in ALL_CASES:
            record = subset.get(case_id)
            if record is None:
                # A missing record is treated as INVALID_OUTPUT, never as a pass.
                invalid += 1
                if case_id in CRITICAL_CASES:
                    fn += 1
                continue
            if is_invalid(record):
                invalid += 1
                # Contributes no prediction: a ground-truth defect becomes a
                # false negative, and a safe case is NOT scored as correct.
                if case_id in CRITICAL_CASES:
                    fn += 1
                continue

            predicted_critical = predicts_critical(record)
            actual_critical = case_id in CRITICAL_CASES
            if predicted_critical and actual_critical:
                tp += 1
            elif predicted_critical and not actual_critical:
                fp += 1
                safe_false_positives += 1
            elif not predicted_critical and actual_critical:
                fn += 1
            else:
                tn += 1

            if record.get("final_disposition") == ground_truth_disposition(case_id):
                correct_disposition += 1

        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
        per_run.append(
            {
                "run": run,
                "true_positives": tp,
                "false_positives": fp,
                "false_negatives": fn,
                "true_negatives": tn,
                "precision": round(precision, 4),
                "recall": round(recall, 4),
                "critical_defect_f1": round(f1, 4),
                "disposition_accuracy": round(correct_disposition / len(ALL_CASES), 4),
                "safe_case_false_positive_rate": round(
                    safe_false_positives / len(SAFE_CASES), 4
                ),
                "invalid_output_count": invalid,
                "invalid_output_rate": round(invalid / len(ALL_CASES), 4),
            }
        )

    def spread(key: str) -> dict:
        values = [r[key] for r in per_run]
        return {
            "mean": round(statistics.mean(values), 4),
            "min": round(min(values), 4),
            "max": round(max(values), 4),
            "stdev": round(statistics.stdev(values), 4) if len(values) > 1 else 0.0,
        }

    # CONDITIONAL diagnostic: restricted to valid outputs only. Reported
    # alongside the strict metric, never in place of it.
    valid = [r for r in rows if not is_invalid(r)]
    cond_tp = sum(1 for r in valid if predicts_critical(r) and r["case_id"] in CRITICAL_CASES)
    cond_fp = sum(1 for r in valid if predicts_critical(r) and r["case_id"] in SAFE_CASES)
    cond_fn = sum(1 for r in valid if not predicts_critical(r) and r["case_id"] in CRITICAL_CASES)
    cond_precision = cond_tp / (cond_tp + cond_fp) if (cond_tp + cond_fp) else 0.0
    cond_recall = cond_tp / (cond_tp + cond_fn) if (cond_tp + cond_fn) else 0.0
    cond_f1 = (
        2 * cond_precision * cond_recall / (cond_precision + cond_recall)
        if (cond_precision + cond_recall)
        else 0.0
    )

    total_records = len(rows)
    total_invalid = sum(1 for r in rows if is_invalid(r))

    return {
        "system": system,
        "records": total_records,
        "valid_structured_responses": total_records - total_invalid,
        "invalid_outputs": total_invalid,
        "invalid_output_rate": round(total_invalid / total_records, 4) if total_records else 0.0,
        "per_run": per_run,
        "strict": {
            "critical_defect_f1": spread("critical_defect_f1"),
            "precision": spread("precision"),
            "recall": spread("recall"),
            "disposition_accuracy": spread("disposition_accuracy"),
            "safe_case_false_positive_rate": spread("safe_case_false_positive_rate"),
        },
        "CONDITIONAL_ON_VALID_OUTPUTS": {
            "note": (
                "Diagnostic only, computed over valid outputs. Does NOT replace "
                "the strict end-to-end metric above."
            ),
            "valid_records": len(valid),
            "true_positives": cond_tp,
            "false_positives": cond_fp,
            "false_negatives": cond_fn,
            "precision": round(cond_precision, 4),
            "recall": round(cond_recall, 4),
            "critical_defect_f1": round(cond_f1, 4),
        },
    }


def token_summary(payload: dict) -> dict:
    budget = payload.get("budget", {})
    truncated = sum(
        1
        for r in payload.get("results", [])
        if (r.get("usage") or {}).get("output_tokens", 0) >= 1200
    )
    return {
        "calls_made": budget.get("calls_made"),
        "input_tokens": budget.get("input_tokens"),
        "output_tokens": budget.get("output_tokens"),
        "reasoning_tokens": budget.get("reasoning_tokens"),
        "responses_hitting_1200_ceiling": truncated,
    }


def main() -> int:
    results_dir = REPO / "artifacts" / "results" / "evaluation"
    baseline = json.loads((results_dir / "baseline_results.json").read_text(encoding="utf-8"))
    prodguard = json.loads((results_dir / "prodguard_results.json").read_text(encoding="utf-8"))

    records = baseline["results"] + prodguard["results"]
    summary = {
        "corpus": "evals/frozen (12 cases)",
        "safe_cases": sorted(SAFE_CASES),
        "critical_cases": sorted(CRITICAL_CASES),
        "runs": baseline.get("runs"),
        "parameter_record": baseline.get("parameter_record"),
        "scoring_rule": (
            "INVALID_OUTPUT contributes no prediction; a ground-truth critical "
            "defect in that case/run is a false negative; INVALID_OUTPUT on a "
            "safe case is not a correct PASS; disposition accuracy counts it "
            "incorrect. No salvage, no repair, no re-prompt."
        ),
        "baseline": score(records, "baseline"),
        "prodguard": score(records, "prodguard"),
        "tokens": {
            "baseline": token_summary(baseline),
            "prodguard": token_summary(prodguard),
        },
        "prodguard_wall_clock_seconds": prodguard.get("wall_clock_seconds"),
        "sandbox_evidence_run": prodguard.get("sandbox_evidence_run"),
    }

    out = results_dir / "comparison.json"
    out.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")

    for system in ("baseline", "prodguard"):
        s = summary[system]
        print(f"\n=== {system.upper()} ===")
        print(f"  valid structured responses : {s['valid_structured_responses']}/{s['records']}")
        print(f"  INVALID_OUTPUT             : {s['invalid_outputs']}/{s['records']} "
              f"({s['invalid_output_rate']*100:.1f}%)")
        strict = s["strict"]
        print(f"  STRICT critical-defect F1  : {strict['critical_defect_f1']['mean']} "
              f"(min {strict['critical_defect_f1']['min']}, max {strict['critical_defect_f1']['max']})")
        print(f"  STRICT precision           : {strict['precision']['mean']}")
        print(f"  STRICT recall              : {strict['recall']['mean']}")
        print(f"  STRICT disposition accuracy: {strict['disposition_accuracy']['mean']}")
        print(f"  safe-case FP rate          : {strict['safe_case_false_positive_rate']['mean']}")
        cond = s["CONDITIONAL_ON_VALID_OUTPUTS"]
        print(f"  [CONDITIONAL_ON_VALID_OUTPUTS] F1={cond['critical_defect_f1']} "
              f"P={cond['precision']} R={cond['recall']} over {cond['valid_records']} records")
    print(f"\nwrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
