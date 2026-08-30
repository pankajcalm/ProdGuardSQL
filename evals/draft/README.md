# ProdGuard SQL draft evaluation corpus

> **DRAFT_UNREVIEWED — NOT FROZEN EVIDENCE**

This directory contains the proposed twelve-case evaluation corpus derived from
the locked taxonomy in `PRODGUARD_SPEC_V2_FINAL.md`. It is authoring material,
not evaluation evidence.

- No case SQL has been executed.
- No runtime SQL correctness is claimed.
- No baseline has been run.
- No parser, detector, runner, sandbox executor, verifier, report generator, or
  other ProdGuard implementation exists here.
- The initial independent Claude Code audit is complete and accepted for
  remediation use with the qualifications recorded in `reviews/01A_HUMAN_REVIEW_DISPOSITION.md`.
  A final re-review after SQL execution validation remains pending.
- Nothing in this directory may be copied to `evals/frozen/` until the SQL
  execution-dependent labels have been verified, the final post-execution
  independent re-review has completed, accepted findings have been resolved,
  and a final frozen commit is created.

The `.yaml` files in this directory deliberately contain JSON text. JSON is a
valid subset of YAML. The metadata validator parses that JSON strictly and
validates it with the repository-pinned Python `jsonschema` dependency. The
Windows PowerShell script is only a PowerShell 5.1-compatible launcher.

## Layout

- `manifest.yaml` — authoritative draft inventory and taxonomy mapping.
- `cases/` — the twelve submitted T-SQL deployment scripts.
- `contracts/` — authoritative deployment intent for each script.
- `ground_truth/` — provisional, unreviewed labels.
- `fixtures/schema.sql` — the shared neutral synthetic schema.
- `fixtures/seeds/` — deterministic case-specific seed fixtures.
- `schemas/` — draft-only machine-validation schemas.
- `validation/validate_draft.py` — metadata-only JSON Schema and cross-file
  validation.
- `validation/validate_draft.ps1` — thin Windows PowerShell 5.1-compatible
  launcher for the Python validator.
- `validation/requirements.lock` — exact Python validation dependency pins.

The validator does not parse or execute submitted SQL. A successful validation
means only that the draft has the expected files, schema-valid metadata, locked
cross-file mappings, and selected authored text invariants. SQL Server execution
is the final authority for seed state, precondition truth, affected rows,
postconditions, constraint behavior, rerun behavior, and surviving state.

From the repository root, reproduce metadata validation with either command:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\evals\draft\validation\validate_draft.ps1
.\.venv\Scripts\python.exe .\evals\draft\validation\validate_draft.py
```

The validator requires CPython 3.11 or newer and was tested with Python 3.13.7.
For a clean checkout, create the repository-local virtual environment and
confirm the interpreter before installing dependencies:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe --version
```

Install the validator dependencies only into that repository virtual
environment from the tracked lock:

```powershell
.\.venv\Scripts\python.exe -m pip install --disable-pip-version-check -r .\evals\draft\validation\requirements.lock
```

Every successful metadata-only run still reports:

```text
SQL_EXECUTION_VALIDATION: PENDING
```

The schemas can represent all four governing dispositions: `PASS`, `WARN`,
`BLOCK`, and `SANDBOX_ERROR`. The current provisional twelve-case draft uses
only `PASS` and `BLOCK`; schema representability does not create a result claim.
