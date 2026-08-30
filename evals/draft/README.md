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
- Independent Claude Code label review is pending.
- Nothing in this directory may be copied to `evals/frozen/` until the SQL
  execution-dependent labels have been verified, the independent review has
  completed, accepted findings have been resolved, and a final frozen commit is
  created.

The `.yaml` files in this directory deliberately contain JSON text. JSON is a
valid subset of YAML, which lets the Phase 0E structural validator use
PowerShell's built-in JSON and JSON Schema support without adding a package.

## Layout

- `manifest.yaml` — authoritative draft inventory and taxonomy mapping.
- `cases/` — the twelve submitted T-SQL deployment scripts.
- `contracts/` — authoritative deployment intent for each script.
- `ground_truth/` — provisional, unreviewed labels.
- `fixtures/schema.sql` — the shared neutral synthetic schema.
- `fixtures/seeds/` — deterministic case-specific seed fixtures.
- `schemas/` — draft-only machine-validation schemas.
- `validation/validate_draft.ps1` — structural and cross-file validation only.

The validator does not parse or execute SQL. A successful validation means only
that the draft has the expected files, schema-valid metadata, and locked
cross-file mappings.
