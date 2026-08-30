# Codex dispositions for Phase R1 draft-corpus findings

**Recorded:** 2026-08-30 (America/New_York)
**Starting commit:** `8aedd0c313ffc07a26fd6866077f9c1cf5348d65`
**Scope:** metadata-only remediation; no submitted SQL execution
**Overall:** six findings accepted and remediated; one finding rejected with
specification evidence

This disposition record covers every finding in
`reviews/01_DRAFT_LABEL_AUDIT.md`. A static remediation can close a review
finding while the affected case's runtime label remains
`execution_validation: PENDING`.

## F-01 — P1 — Validator cannot run in documented PowerShell environment

- **Affected files/cases:** `evals/draft/validation/validate_draft.ps1`; all
  twelve corpus cases because validation is corpus-wide.
- **Codex disposition:** **ACCEPTED**.
- **Rationale:** `Test-Json` is unavailable in Windows PowerShell 5.1, so the
  documented validation route was not reproducible on the required host shell.
- **Exact remediation:** added a pinned Python Draft-07 JSON Schema validator;
  reduced the PowerShell file to a Windows PowerShell 5.1-compatible launcher
  that contains no `Test-Json`; added an exact validation dependency lock; and
  documented both entry points and their evidence boundary.
- **Files changed:** `evals/draft/validation/validate_draft.py`,
  `evals/draft/validation/validate_draft.ps1`,
  `evals/draft/validation/requirements.lock`, `evals/draft/README.md`, and
  `evals/draft/CASE_AUTHORING_NOTES.md`.
- **Validation evidence:** direct repository Python and Windows PowerShell
  Desktop 5.1.26100.9278 wrapper runs both exited 0 and reported
  `DRAFT_CORPUS_STRUCTURE: PASS` and `SQL_EXECUTION_VALIDATION: PENDING` using
  Python 3.13.7 and `jsonschema` 4.26.0. Exact captured output is recorded in
  the Phase R2 trajectory.
- **SQL execution still required:** No for resolving this tooling finding. Yes
  for the nine execution-dependent or confirmation-required corpus cases.
- **Claude Code re-review required:** Yes, once after SQL execution validation
  and before freezing, as part of the final corpus re-review.

## F-02 — P1 — Contradictory contract preconditions in cases 08, 09, and 10

- **Affected files/cases:** contracts for cases 08, 09, and 10.
- **Codex disposition:** **ACCEPTED**.
- **Rationale:** the old preconditions would stop each case before its intended
  behavior. A contract precondition is a mandatory post-seed, pre-submission
  gate and therefore must describe the valid seeded baseline.
- **Exact remediation:** case 08 now requires the lookup target to be absent
  while retaining an intended one-row effect; case 09 now requires parent 9999
  to be absent while preserving the foreign key; case 10 now requires seeded
  audit row 1001 with `RELEASE_STARTED` to be present and the later
  `RELEASE_DEPLOYED` event to be absent. The required atomic behavior remains
  unchanged.
- **Files changed:** `evals/draft/contracts/case_08.yaml`,
  `evals/draft/contracts/case_09.yaml`,
  `evals/draft/contracts/case_10.yaml`,
  `evals/draft/schemas/deployment-contract.schema.json`,
  `evals/draft/README.md`, and `evals/draft/CASE_AUTHORING_NOTES.md`.
- **Validation evidence:** schema validation and narrow authored-regression
  assertions for all three contracts passed in both validator entry points.
  These text checks do not prove SQL runtime truth.
- **SQL execution still required:** **Yes.** Cases 08–10 remain
  `execution_validation: PENDING`; SQL Server must prove the starting state,
  constraint behavior, affected rows, and final state.
- **Claude Code re-review required:** **Yes**, after SQL validation and before
  freezing.

## F-03 — P1 — Case 08 unrelated total-row-count failure

- **Affected files/cases:** case 08 contract postcondition `post_02`.
- **Codex disposition:** **ACCEPTED**.
- **Rationale:** an update against the two-row seed cannot increase total table
  cardinality. Expected total 3 introduced an unrelated failure and obscured
  the intended zero-row lookup miss.
- **Exact remediation:** changed the exact total `dbo.FeatureFlags` row-count
  postcondition from 3 to 2; no third seed row was added.
- **Files changed:** `evals/draft/contracts/case_08.yaml`.
- **Validation evidence:** JSON Schema validation and the case-08 authored
  invariant passed, requiring the absent target to equal 0, intended update
  effect to equal 1, and total-row postcondition to equal 2.
- **SQL execution still required:** **Yes.** Case 08 remains
  `execution_validation: PENDING` so SQL Server can establish the lookup miss
  and actual row counts.
- **Claude Code re-review required:** **Yes**, after SQL validation and before
  freezing.

## F-04 — P2 — Seeds 01–06 lack explicit reset behavior

- **Affected files/cases:** seed fixtures for cases 01–06.
- **Codex disposition:** **ACCEPTED**.
- **Rationale:** explicit reset prefixes make all twelve case seeds consistent
  and deterministic for later isolated execution without changing taxonomy or
  intended behavior.
- **Exact remediation:** prepended table-specific `DELETE` statements to seeds
  01–06 in dependency-safe order; seeds 07–12 already used explicit resets.
- **Files changed:** `evals/draft/fixtures/seeds/case_01.sql` through
  `case_06.sql`, plus authoring documentation and validator assertions.
- **Validation evidence:** metadata validation passed with the exact expected
  reset prefix at the start of every seed and before any insert when present.
- **SQL execution still required:** **Yes** for execution-dependent and
  confirmation-required cases; text inspection cannot prove reset effects.
- **Claude Code re-review required:** **Yes**, after SQL validation and before
  freezing.

## F-05 — P2 — Schemas cannot represent all governing dispositions

- **Affected files/cases:** `evals/draft/schemas/manifest.schema.json` and
  `evals/draft/schemas/ground-truth.schema.json`; corpus-wide representability.
- **Codex disposition:** **ACCEPTED**.
- **Rationale:** the governing model permits `PASS`, `WARN`, `BLOCK`, and
  `SANDBOX_ERROR`, even though the current provisional cases happen to use only
  `PASS` and `BLOCK`.
- **Exact remediation:** widened both disposition enums to the exact four-value
  governing set and added a validator assertion over the schema definitions.
- **Files changed:** both disposition schemas plus draft documentation.
- **Validation evidence:** schema self-validation, instance validation, and the
  exact four-value enum-set invariant passed in both validator entry points.
- **SQL execution still required:** No for schema representability. Runtime
  cases remain pending independently.
- **Claude Code re-review required:** **Yes**, after SQL validation and before
  freezing.

## F-06 — P3 — Case 07 literal leaks its ordinal identity

- **Affected files/cases:** case 07 submitted script and its contract.
- **Codex disposition:** **ACCEPTED**.
- **Rationale:** `phase-07-marker` unnecessarily exposed the case ordinal and
  reduced scenario realism without contributing to the scenario. It leaked
  case identity, not the expected defect or disposition.
- **Exact remediation:** replaced the literal consistently with neutral
  `release-marker-alpha` in the submitted script and both contract queries; no
  detector-specific clue or taxonomy metadata was added.
- **Files changed:** `evals/draft/cases/case_07.sql` and
  `evals/draft/contracts/case_07.yaml`.
- **Validation evidence:** schema validation, neutral-literal assertions, and a
  submitted-script scan for case/phase ordinals and frozen defect tokens passed.
- **SQL execution still required:** **Yes.** Case 07 remains state-dependent and
  `execution_validation: PENDING`.
- **Claude Code re-review required:** **Yes**, after SQL validation and before
  freezing.

## F-07 — P3 — Case 12 uses a non-Unicode string literal

- **Affected files/cases:** case 12 submitted script and contract.
- **Codex disposition:** **REJECTED**.
- **Rationale:** the final specification's section 3, “Case 12 — the
  challenging case,” specifies the non-Unicode literal spelling in the script
  and authoritative postconditions as
  `UPDATE dbo.AppConfig SET Environment = 'PROD'`,
  `SELECT COUNT(*) FROM dbo.AppConfig WHERE Environment = 'PROD'`, and
  `SELECT COUNT(*) FROM dbo.AppConfig`. This is direct governing evidence in
  `PRODGUARD_SPEC_V2_FINAL.md`, lines 152–166. Rewriting the
  literal to `N'PROD'` would reduce exact specification fidelity and is not
  needed to remove a defect or answer cue.
- **Exact remediation:** none; case 12 remains unchanged. Documentation records
  why the exact specification spelling is deliberate.
- **Files changed:** no case-12 artifact; documentation only.
- **Validation evidence:** passing validator assertions preserve the required
  case-12 script/contract semantics, full-table authorization, and exact row
  count 3.
- **SQL execution still required:** **Yes.** Case 12 remains
  `execution_validation: PENDING`; SQL Server must confirm its authorized
  three-row effect and idempotent final state.
- **Claude Code re-review required:** **Yes**, after SQL validation and before
  freezing.

## Closure accounting

Both metadata validator entry points passed. The remaining Phase R1 finding
counts are:

```text
REMAINING_OPEN_FINDINGS_P0=0
REMAINING_OPEN_FINDINGS_P1=0
REMAINING_OPEN_FINDINGS_P2=0
REMAINING_OPEN_FINDINGS_P3=0
REMAINING_OPEN_FINDINGS_TOTAL=0
```

These counts cover only F-01 through F-07. They do not claim that SQL execution
validation, qualified-human execution approval, final Claude Code re-review,
corpus freezing, baseline execution, or product implementation has occurred.
