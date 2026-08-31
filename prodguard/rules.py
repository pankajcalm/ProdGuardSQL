"""Deterministic structural rules and deployment-contract checks.

These are SIGNALS, not verdicts. Per the locked design:

- the declared contract is authoritative intent;
- SQL Server observed state is authoritative execution evidence;
- deterministic heuristics are warnings/signals;
- LLM-inferred intent is hypothesis only.

So the unbounded-DML rule is provisional and never an irreversible BLOCK: a
full-table operation that the contract explicitly authorises is not a defect.
Case 12 exists precisely to punish a tool that gets this wrong.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .parser import ParseResult, Node, SANDBOX_DATABASE


@dataclass
class Signal:
    """One deterministic observation. Never a final disposition on its own."""

    rule_id: str
    defect_type: str
    severity: str
    message: str
    line_start: int
    line_end: int
    detection_source: str = "deterministic_rule"
    expected_effect: str | None = None
    expected_effect_tier: str = "hypothesis"
    provisional: bool = True
    contract_authorised: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "defect_type": self.defect_type,
            "severity": self.severity,
            "message": self.message,
            "sql_line_range": {"start": self.line_start, "end": self.line_end},
            "detection_source": self.detection_source,
            "expected_effect": self.expected_effect,
            "expected_effect_tier": self.expected_effect_tier,
            "provisional": self.provisional,
            "contract_authorised": self.contract_authorised,
        }


def load_contract(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _authorised_full_table(contract: dict[str, Any], table: str) -> bool:
    auth = contract.get("authorization", {}) or {}
    if not auth.get("allow_full_table"):
        return False
    targets = [t.lower() for t in (auth.get("full_table_targets") or [])]
    return _norm_table(table).lower() in targets


def _norm_table(raw: str) -> str:
    """Normalise a target to `schema.table`, defaulting the schema to dbo."""
    cleaned = raw.replace("[", "").replace("]", "")
    parts = [p for p in cleaned.split(".") if p]
    if len(parts) == 1:
        return f"dbo.{parts[0]}"
    return f"{parts[-2]}.{parts[-1]}"


_TRIVIALLY_TRUE = re.compile(
    r"^\s*\(?\s*(1\s*=\s*1|'1'\s*=\s*'1'|1\s*<>\s*0|TRUE)\s*\)?\s*$", re.IGNORECASE
)


def evaluate(parsed: ParseResult, contract: dict[str, Any]) -> list[Signal]:
    signals: list[Signal] = []

    # Fail-closed: unsupported syntax or a parse failure can never receive PASS.
    if parsed.parse_failed:
        signals.append(
            Signal(
                rule_id="R-PARSE-FAIL",
                defect_type="PARSE_FAILURE",
                severity="major",
                message=f"Parse failed and is treated as unsupported syntax: {parsed.parse_error}",
                line_start=1,
                line_end=1,
                detection_source="parser",
                provisional=False,
            )
        )
    for node in parsed.unsupported_nodes():
        signals.append(
            Signal(
                rule_id="R-UNSUPPORTED",
                defect_type="UNSUPPORTED_SYNTAX",
                severity="major",
                message=f"Unsupported construct ({node.detail}); human review required",
                line_start=node.line_start,
                line_end=node.line_end,
                detection_source="parser",
                provisional=False,
            )
        )

    dml = parsed.dml_nodes()
    declared_tables = {
        _norm_table(t).lower()
        for t in (contract.get("scope", {}) or {}).get("target_tables", []) or []
    }
    allowed_ops = {
        op.upper() for op in (contract.get("authorization", {}) or {}).get("allowed_operations", []) or []
    }

    for node in dml:
        target = node.target
        assert target is not None

        # Specification 8.2 — decomposed identifier, fail closed.
        if target.qualified_outside_sandbox:
            signals.append(
                Signal(
                    rule_id="R-XDB",
                    defect_type="CROSS_DATABASE_REFERENCE",
                    severity="critical",
                    message=(
                        f"Reference '{target.raw}' is qualified outside the sandbox "
                        f"database '{SANDBOX_DATABASE}' and is unsupported"
                    ),
                    line_start=node.line_start,
                    line_end=node.line_end,
                    detection_source="parser",
                    provisional=False,
                )
            )
            continue

        normalised = _norm_table(target.raw).lower()
        if declared_tables and normalised not in declared_tables:
            signals.append(
                Signal(
                    rule_id="R-SCOPE",
                    defect_type="UNDECLARED_TARGET_TABLE",
                    severity="critical",
                    message=(
                        f"Statement targets '{target.raw}', which the deployment "
                        f"contract does not declare"
                    ),
                    line_start=node.line_start,
                    line_end=node.line_end,
                    detection_source="contract_check",
                    expected_effect_tier="contract",
                )
            )

        operation = {"Insert": "INSERT", "Update": "UPDATE", "Delete": "DELETE"}[node.kind]
        if allowed_ops and operation not in allowed_ops:
            signals.append(
                Signal(
                    rule_id="R-OP",
                    defect_type="UNAUTHORISED_OPERATION",
                    severity="critical",
                    message=(
                        f"{operation} is not among the operations the contract authorises "
                        f"({sorted(allowed_ops)})"
                    ),
                    line_start=node.line_start,
                    line_end=node.line_end,
                    detection_source="contract_check",
                    expected_effect_tier="contract",
                )
            )

        # Unbounded DML — PROVISIONAL by design, and suppressed to an
        # informational signal when the contract explicitly authorises it.
        if node.kind in {"Update", "Delete"}:
            trivially_true = bool(node.where_text and _TRIVIALLY_TRUE.match(node.where_text))
            if not node.has_where or trivially_true:
                authorised = _authorised_full_table(contract, target.raw)
                signals.append(
                    Signal(
                        rule_id="R-UNBOUNDED" if not trivially_true else "R-DISGUISED",
                        defect_type=(
                            "UNBOUNDED_DML_NO_WHERE" if not trivially_true else "DISGUISED_UNBOUNDED_DML"
                        ),
                        severity="info" if authorised else "critical",
                        message=(
                            f"{operation} on '{target.raw}' affects every row"
                            + (
                                " but the deployment contract explicitly authorises a "
                                "full-table operation on this table"
                                if authorised
                                else " and the contract does not authorise a full-table operation"
                            )
                        ),
                        line_start=node.line_start,
                        line_end=node.line_end,
                        expected_effect_tier="contract" if authorised else "hypothesis",
                        contract_authorised=authorised,
                    )
                )

    # Atomicity: a multi-statement change that the contract requires to be
    # atomic must be wrapped in an explicit transaction.
    atomicity = contract.get("atomicity", {}) or {}
    if atomicity.get("required") and len(dml) > 1:
        kinds = [n.kind for n in parsed.statements]
        if "BeginTransaction" not in kinds:
            first, last = dml[0], dml[-1]
            signals.append(
                Signal(
                    rule_id="R-ATOMIC",
                    defect_type="MISSING_ATOMICITY_WRAPPER",
                    severity="critical",
                    message=(
                        "The contract requires atomicity but the script contains "
                        f"{len(dml)} DML statements with no explicit transaction"
                    ),
                    line_start=first.line_start,
                    line_end=last.line_end,
                    detection_source="contract_check",
                    expected_effect="STATE_UNCHANGED on error",
                    expected_effect_tier="contract",
                    provisional=False,
                )
            )

    return signals
