# Amendment 003 - preflight decoupling and draft corpus authority

**Recorded:** 2026-08-30 (America/New_York)
**Status:** ACTIVE

## Process correction

The earlier gate sequence made evaluation-corpus authoring depend on complete
infrastructure preflight. That dependency was stronger than necessary. A
proposed corpus may now be authored under `evals/draft/` while SQL Server
authentication diagnosis remains unresolved.

The integrity-critical requirement is not that drafting wait for every
infrastructure gate. It is that the corpus be independently reviewed,
execution-validated where required, resolved against accepted review findings,
and frozen in Git before any detector implementation begins.

## Draft authority boundary

Artifacts under `evals/draft/`:

- are proposals, not frozen evidence;
- may carry only provisional labels;
- may not support a claimed baseline, ProdGuard, correctness, safety, or
  improvement result;
- may not move to `evals/frozen/` until state-dependent behavior is verified
  against SQL Server, Claude Code completes the disclosed independent-model
  label review, accepted findings are resolved, and the final frozen commit is
  created.

SQL authentication and model preflight must pass before final evaluation and
before the frozen corpus is finalized. Model preflight passed in Phase 0E; SQL
authentication remains a separate gate.

## Protections unchanged

This amendment does not weaken or bypass:

- disposable sandbox execution;
- qualified-human execution approval;
- freeze-before-detector integrity;
- independent label review;
- clean-environment reproducibility;
- credential protections;
- identical baseline and ProdGuard cases and contract text;
- the prohibition on claiming results from unverified draft cases.

No parser, detector, deterministic rule, baseline runner, analysis agent,
sandbox executor, verifier, report generator, or UI is authorized by this
amendment.
