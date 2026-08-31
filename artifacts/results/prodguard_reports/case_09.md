# ProdGuard SQL review — case_09

**Disposition:** BLOCK

**Rationale:** 2 critical defect(s) confirmed by deterministic and contract checks

## Human approval gate

- Decision: APPROVED
- Rationale: Human authorized exactly one disposable synthetic SQL Server container for corpus validation (phrase: APPROVE ONE SQL VALIDATION CONTAINER).
- Reviewer: human operator (local supervisor session)
- Timestamp: 2026-08-31T11:29:46Z

## Findings

### case_09_V-RUNTIME-ERROR_001

- Defect type: `REFERENTIAL_INTEGRITY_FAILURE`
- Severity: **critical**
- SQL lines: 1–1
- Detection source: `sandbox_execution`
- Expected effect: 1 row(s) changed (tier: contract)
- Observed effect: first run changed 0 row(s); second run state changed = False; SQL error observed on both runs
- Supporting artifact: `artifacts/results/r4d-runtime-validation/run-95357ffd783044649bd5add635e6d223/cases/case_09/runtime_validation.json`
- Verifier result: `confirmed`

### case_09_V-POSTCONDITION_002

- Defect type: `COMPOSITIONAL_FAILURE`
- Severity: **critical**
- SQL lines: 1–1
- Detection source: `sandbox_execution`
- Expected effect: all declared postconditions hold (tier: contract)
- Observed effect: first run changed 0 row(s); second run state changed = False; SQL error observed on both runs
- Supporting artifact: `artifacts/results/r4d-runtime-validation/run-95357ffd783044649bd5add635e6d223/cases/case_09/runtime_validation.json`
- Verifier result: `confirmed`

## Analysis agent

- Proposed disposition: BLOCK
- Reasoning: INSERT violates the declared referential-integrity intent: parent 9999 is absent, causing FK failure, zero inserted rows, and failed postcondition.
