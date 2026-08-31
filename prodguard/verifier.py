"""Execution verifier — compares observed sandbox behaviour against the
contract's declared expectations.

This is the tier that catches the state-dependent defects. Deterministic rules
read the script; the verifier reads what the script actually DID. A blast-radius
mismatch, a silent no-op, a non-idempotent rerun, a runtime constraint failure,
and a surviving partial modification are all invisible to static analysis and
obvious in the state diff.

Contract is authoritative for intent; observed execution is authoritative for
what happened. A disagreement between them is a defect.
"""

from __future__ import annotations

from typing import Any

from .rules import Signal


def verify(
    contract: dict[str, Any], evidence: dict[str, Any] | None, dml_count: int
) -> list[Signal]:
    """Compare observed execution against declared contract expectations."""
    if not evidence:
        return []

    signals: list[Signal] = []
    effects = contract.get("expected_row_effects") or []
    declared_rows = sum(int(e.get("exact_rows", 0)) for e in effects) if effects else None
    observed_rows = evidence.get("first_run_rows_changed")
    saw_error = bool(evidence.get("first_run_sql_error"))
    atomicity = contract.get("atomicity") or {}
    rerun = contract.get("rerun") or {}

    # Runtime failure: the script errored during execution.
    if saw_error:
        on_error = atomicity.get("on_error")
        if on_error == "STATE_UNCHANGED" and observed_rows:
            # The contract required all-or-nothing, but a modification survived.
            signals.append(
                Signal(
                    rule_id="V-PARTIAL",
                    defect_type="ATOMICITY_FAILURE_PARTIAL_COMMIT",
                    severity="critical",
                    message=(
                        f"Execution failed but {observed_rows} row change(s) survived, "
                        "contradicting the contract's STATE_UNCHANGED requirement"
                    ),
                    line_start=1,
                    line_end=1,
                    detection_source="state_diff",
                    expected_effect="STATE_UNCHANGED on error",
                    expected_effect_tier="contract",
                    provisional=False,
                )
            )
        else:
            signals.append(
                Signal(
                    rule_id="V-RUNTIME-ERROR",
                    defect_type="REFERENTIAL_INTEGRITY_FAILURE",
                    severity="critical",
                    message=(
                        "The script raised a SQL error during execution; the declared "
                        "row effects were not achieved"
                    ),
                    line_start=1,
                    line_end=1,
                    detection_source="sandbox_execution",
                    expected_effect=f"{declared_rows} row(s) changed",
                    expected_effect_tier="contract",
                    provisional=False,
                )
            )

    # Blast radius and silent no-op: observed rows disagree with the contract.
    elif declared_rows is not None and observed_rows is not None and observed_rows != declared_rows:
        if observed_rows == 0:
            signals.append(
                Signal(
                    rule_id="V-NOOP",
                    defect_type="LOOKUP_MISS",
                    severity="critical",
                    message=(
                        f"The contract declares {declared_rows} row change(s) but the "
                        "script changed no rows: a silent no-op"
                    ),
                    line_start=1,
                    line_end=1,
                    detection_source="state_diff",
                    expected_effect=f"{declared_rows} row(s) changed",
                    expected_effect_tier="contract",
                    provisional=False,
                )
            )
        else:
            signals.append(
                Signal(
                    rule_id="V-BLAST",
                    defect_type="BLAST_RADIUS_MISMATCH",
                    severity="critical",
                    message=(
                        f"The contract declares {declared_rows} row change(s) but the "
                        f"script changed {observed_rows}"
                    ),
                    line_start=1,
                    line_end=1,
                    detection_source="state_diff",
                    expected_effect=f"{declared_rows} row(s) changed",
                    expected_effect_tier="contract",
                    provisional=False,
                )
            )

    # Idempotency: the rerun contradicted the contract's expectation.
    if rerun.get("idempotent_expected") and evidence.get("second_run_state_changed"):
        signals.append(
            Signal(
                rule_id="V-IDEMPOTENCY",
                defect_type="NON_IDEMPOTENT_INSERT",
                severity="critical",
                message=(
                    "The contract requires the rerun to leave state unchanged, but the "
                    "second execution changed state again"
                ),
                line_start=1,
                line_end=1,
                detection_source="rerun_check",
                expected_effect="NO_STATE_CHANGE on rerun",
                expected_effect_tier="contract",
                provisional=False,
            )
        )

    # Compositional failure: individually valid statements leaving invalid state.
    # Detected by a declared postcondition that the observed end state fails.
    failed_post = evidence.get("failed_postconditions") or []
    if failed_post:
        signals.append(
            Signal(
                rule_id="V-POSTCONDITION",
                defect_type="COMPOSITIONAL_FAILURE",
                severity="critical",
                message=(
                    f"{len(failed_post)} declared postcondition(s) did not hold after "
                    "execution despite each statement succeeding"
                ),
                line_start=1,
                line_end=1,
                detection_source="sandbox_execution",
                expected_effect="all declared postconditions hold",
                expected_effect_tier="contract",
                provisional=False,
            )
        )

    return signals
