"""Disposition policy, evidence schema, and Markdown/JSON report generation.

Disposition policy, fail-closed:

- SANDBOX_ERROR  the sandbox was required but did not produce usable evidence
- BLOCK          a confirmed critical defect
- WARN           unsupported syntax, unverified critical claim, or an
                 INVALID_OUTPUT from the agent
- PASS           only when nothing above applies

An INVALID_OUTPUT from the analysis agent NEVER yields PASS. A truncated or
unparseable response is not a prediction, and a safety tool must not read
silence as approval.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

EVIDENCE_FIELDS = [
    "case_id",
    "finding_id",
    "defect_type",
    "severity",
    "final_disposition",
    "sql_line_range",
    "detection_source",
    "expected_effect",
    "observed_effect",
    "supporting_artifact_path",
    "human_checkpoint",
    "verifier_result",
]


def decide_disposition(
    signals: list[dict[str, Any]],
    agent_output: dict[str, Any] | None,
    agent_invalid: bool,
    sandbox_required: bool,
    sandbox_evidence: dict[str, Any] | None,
) -> tuple[str, str]:
    """Return (disposition, rationale). Fail closed at every branch."""
    if sandbox_required and not sandbox_evidence:
        return "SANDBOX_ERROR", "Execution evidence was required but is unavailable"

    hard = [s for s in signals if s["severity"] == "critical" and not s.get("contract_authorised")]
    unsupported = [s for s in signals if s["defect_type"] in {"UNSUPPORTED_SYNTAX", "PARSE_FAILURE"}]

    if unsupported:
        # Unsupported syntax can never receive PASS.
        return "WARN", f"{len(unsupported)} unsupported construct(s); human review required"

    if hard:
        return "BLOCK", f"{len(hard)} critical defect(s) confirmed by deterministic and contract checks"

    if agent_invalid:
        # Never read an unparseable agent response as approval.
        return "WARN", "Analysis agent produced INVALID_OUTPUT; not treated as approval"

    if agent_output:
        proposed = agent_output.get("final_disposition")
        if proposed == "BLOCK":
            # The agent's inference is the lowest tier. Without a confirming
            # deterministic or execution signal it cannot force BLOCK, but it
            # is preserved as a warning rather than discarded.
            return "WARN", "Analysis agent proposed BLOCK but no higher-tier evidence confirms it"
        if proposed in {"WARN", "SANDBOX_ERROR"}:
            return proposed, "Analysis agent disposition retained"

    return "PASS", "No critical defect; script is consistent with the deployment contract"


def build_findings(
    case_id: str,
    signals: list[dict[str, Any]],
    disposition: str,
    sandbox_evidence: dict[str, Any] | None,
    approval: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    findings = []
    for index, signal in enumerate(signals, start=1):
        observed = None
        artifact = None
        verifier = "not_verified"
        if sandbox_evidence:
            observed = sandbox_evidence.get("observed_effect")
            artifact = sandbox_evidence.get("artifact_path")
            verifier = sandbox_evidence.get("verifier_result", "not_verified")
        severity = signal["severity"]
        # A critical claim that was never verified may not sit inside a PASS.
        if disposition == "PASS" and severity == "critical" and verifier != "confirmed":
            severity = "info"
        findings.append(
            {
                "case_id": case_id,
                "finding_id": f"{case_id}_{signal['rule_id']}_{index:03d}",
                "defect_type": signal["defect_type"],
                "severity": severity,
                "final_disposition": disposition,
                "sql_line_range": signal["sql_line_range"],
                "detection_source": signal["detection_source"],
                "expected_effect": signal.get("expected_effect"),
                "expected_effect_tier": signal.get("expected_effect_tier"),
                "observed_effect": observed,
                "supporting_artifact_path": artifact,
                "human_checkpoint": approval,
                "verifier_result": verifier,
            }
        )
    return findings


def render_markdown(record: dict[str, Any]) -> str:
    lines = [
        f"# ProdGuard SQL review — {record['case_id']}",
        "",
        f"**Disposition:** {record['final_disposition']}",
        "",
        f"**Rationale:** {record['rationale']}",
        "",
        "## Human approval gate",
        "",
    ]
    approval = record.get("human_checkpoint")
    if approval:
        lines += [
            f"- Decision: {approval.get('decision')}",
            f"- Rationale: {approval.get('rationale')}",
            f"- Reviewer: {approval.get('reviewer')}",
            f"- Timestamp: {approval.get('timestamp')}",
        ]
    else:
        lines.append("- No execution was requested for this case.")

    lines += ["", "## Findings", ""]
    if not record["findings"]:
        lines.append("No findings.")
    for finding in record["findings"]:
        span = finding["sql_line_range"]
        lines += [
            f"### {finding['finding_id']}",
            "",
            f"- Defect type: `{finding['defect_type']}`",
            f"- Severity: **{finding['severity']}**",
            f"- SQL lines: {span['start']}–{span['end']}",
            f"- Detection source: `{finding['detection_source']}`",
            f"- Expected effect: {finding.get('expected_effect')} "
            f"(tier: {finding.get('expected_effect_tier')})",
            f"- Observed effect: {finding.get('observed_effect')}",
            f"- Supporting artifact: `{finding.get('supporting_artifact_path')}`",
            f"- Verifier result: `{finding['verifier_result']}`",
            "",
        ]

    agent = record.get("agent")
    lines += ["## Analysis agent", ""]
    if agent and agent.get("invalid_output"):
        lines.append(
            "- `INVALID_OUTPUT` — the agent response was unparseable or truncated. "
            "It contributed no prediction and was not treated as approval."
        )
    elif agent:
        lines.append(f"- Proposed disposition: {agent.get('final_disposition')}")
        lines.append(f"- Reasoning: {agent.get('reasoning')}")
    else:
        lines.append("- Not invoked.")
    lines.append("")
    return "\n".join(lines)


def write_reports(out_dir: Path, record: dict[str, Any]) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / f"{record['case_id']}.json"
    md_path = out_dir / f"{record['case_id']}.md"
    json_path.write_text(
        json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
    )
    md_path.write_text(render_markdown(record), encoding="utf-8", newline="\n")
    return json_path, md_path
