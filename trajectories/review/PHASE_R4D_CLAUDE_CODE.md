# Phase R4D — targeted R4C remediation review trajectory (Claude Code)

**Recorded:** 2026-08-30 (America/New_York)
**Phase:** R4D — targeted review of the R4C runtime-harness remediation
**Reviewer:** Claude Code (independent-model review substitution)
**Review document produced:** `reviews/07_R4C_TARGETED_REVIEW.md`

This trajectory records the actions taken, commands run, and evidence gathered.
It contains no private chain-of-thought.

## Reviewer limits

Not a qualified-human review and not a DBA review. Static, offline, and
independent-model only. Does not discharge the qualified-human
execution-approval gate, the independent label review, or DBA sign-off on T-SQL
semantics. Establishes no live SQL Server behavior. The R3 snapshot failure root
cause remains UNKNOWN and is not attributed to any component.

## Constraints observed

Read-only review. No file under `evals/draft/**` was modified; no existing
source file was modified. No Docker, sqlcmd, SQL Server, or LocalDB was
contacted. No submitted SQL was executed. No OpenAI or other model API was
called. No ProdGuard product code was implemented. `evals/frozen` was not
created. Git history was not rewritten. Exactly two new files were created:
`reviews/07_R4C_TARGETED_REVIEW.md` and this trajectory.

## A. Starting state

~~~text
git status --short --branch   -> ## main            (clean working tree)
git branch --show-current     -> main
git rev-parse HEAD            -> e40c4a01cd0541cf7886e9a8910809d150b9938d
~~~

All three expectations matched. Review proceeded.

Diff scope: `b1dca71b6390d6dcbf677ff17019cdcc97c62abb..e40c4a01cd0541cf7886e9a8910809d150b9938d`
— 8 files, 10098 insertions, 120 deletions.

Corpus boundary confirmed with `git diff --name-only` over the range: the only
files under `evals/draft` are the six validation-harness files. No case,
contract, seed, schema, ground-truth, or label file appears in the diff. All 12
ground-truth labels remain `DRAFT_UNREVIEWED`; `evals/` contains only `draft`.

## B. R4B-01 — hex transport

Read `validate_runtime.py:1152-1175` (snapshot SQL generator),
`:2424-2542` (envelope parser), `:1193-1213` (canonicalization), and the
corresponding tests at `tests/test_runtime_harness.py:748-916` and `:1236-1265`.

Ran read-only in-memory probes constructing envelopes and asserting parser
behavior. Newline preservation and hash distinctness confirmed; LF, CRLF, and
collapsed variants produced three distinct canonical hashes. Hex wrapped at
arbitrary positions reassembled to the identical canonical hash. Empty array and
astral-plane Unicode round-tripped. Twelve fail-closed paths each returned their
specific classification (odd length, non-hex character, duplicate JSON keys,
truncated JSON, corrupt UTF-16LE, lone surrogate, missing/duplicate/reversed
sentinel, surrounding output, unexpected stderr, NaN constant). Lowercase hex
was correctly accepted.

Verdict: VERIFIED. No parser path can silently normalize semantic data.

## C. R4B-02 — live orchestration

Mapped `validate_runtime_live.py` structure (Protocol at `:273-348`, concrete
adapter at `:887-3131`, case driver `_run_one_case` at `:3191-3408`, run driver
`run_live_orchestration` at `:3410-3674`, CLI `main` at `:3676-3697`). Confirmed
the 27 required checkpoints map onto `GLOBAL_SUCCESS_SEQUENCE` (16) and
`CASE_SUCCESS_SEQUENCE` (17), each gated by `_require_true` after `_invoke`.

Exercised `run_live_orchestration` with in-process fake adapters:

- Failed each of eighteen pre-execution gates in turn; submitted-script launch
  count stayed 0 in every case, and each produced the expected failure
  classification.
- Built a faithful `SQLCMD_IDENTITY` record via `build_sqlcmd_identity_record`
  from synthetic ODBC help text so the step-9 readiness gate could be passed
  legitimately. Happy path: `PASS`, 9 cases, exactly 18 submitted-script
  launches, cleanup 1, residue 1, metadata 1.
- Failed `run_every_precondition` for `case_06` only: blocked at
  `12.case_06.e_require_preconditions_matched`, cases 07–12 never touched,
  metadata update suppressed, cleanup and residue still ran.
- `BLOCKED_BY_INFRASTRUCTURE` and `MISMATCHED` classifications each suppressed
  the metadata update.

Confirmed `start_attempted` is set as the first statement of
`start_one_isolated_container` (`:1269`), leaving no orphan-container window,
and that `cleanup_owned_container` (`:2986-3051`) is label-scoped with identity
re-verification before removal.

Verdict: VERIFIED. Stop gates are connected to the live path.

## D. Authorization boundary

Read `inspect_authorization` (`:3134-3144`), `AuthorizationRecord` (`:169-190`),
`FixedLiveConfiguration` (`:143-166`), `_validate_docker_argv` (`:496-521`),
`_generate_sa_password` (`:989-995`), `_password_wrapper` (`:1030-1036`).

Probed six token forms (absent, wrong case, trailing space, empty, suffixed,
unrelated): all returned `AUTHORIZATION_REQUIRED` with `adapter_constructed=False`
and zero factory invocations. The exact token invoked the factory. Probed five
CLI argument forms (`--image`, `--container`, `--sql`, `--database`, bare case
id): all refused with `UNEXPECTED_ARGUMENT` and exit 2.

Confirmed every `FixedLiveConfiguration` field is `init=False`; the
authorization record refuses credential/identity claims; and a repository-wide
search for `localdb`, `pyodbc`, `pymssql`, `sqlalchemy`, `Server=`, and
`Data Source=` in `evals/draft/validation/*.py` returned no matches.

Verdict: VERIFIED. No native/LocalDB connection path exists.

## E. R4B-03 — ordering/collation

Read `_snapshot_rows_issue` (`validate_runtime.py:1117-1145`), `TABLE_CATALOG`
(`:1093-1105`), `canonicalize_rows` (`:1193-1213`), snapshot SQL `ORDER BY`
(`:1166`), and `test_string_key_order_is_preserved_without_python_collation_emulation`
(`tests/test_runtime_harness.py:1236-1265`).

Confirmed the monotonic check is gated on `numeric_order_is_portable`
(all-integer stable keys); string-keyed tables preserve returned order;
duplicate stable-key tuples remain rejected for all tables; canonical hash is
order-sensitive. `database_collation` is a required per-case field.

Verdict: VERIFIED for the static invariant. Actual SQL Server collation behavior
classified `LIVE_VALIDATION_REQUIRED`.

## F. R4B-04 — stderr policy

Read `CommandOutputPolicy` (`:329-355`), `COMMAND_OUTPUT_POLICIES` (`:357-380`),
`_sqlcmd_option_is_listed` (`:2678-2684`), `build_sqlcmd_identity_record`
(`:2687-2746`), `SQLCMD_SNAPSHOT_OPTIONS` (`:3778-3797`), and
`execute_submitted_script` (`validate_runtime_live.py:2211-2290`).

Confirmed per-class policy, that submitted stderr is never fed to the snapshot
parser, that the expected-error branch precedes the generic success check so a
nonzero exit for cases 09/10 is not misread as infrastructure failure, and that
the comparison record is persisted before the abort raise. Confirmed `-r1` is
retained and that no live-verification claim is made anywhere; the only status
emitted is `DOCKER_SQL_SQLCMD_API_EXECUTION: NOT_INVOKED`.

Verdict: VERIFIED as static policy. `-r1` live routing classified
`LIVE_VALIDATION_REQUIRED`.

## G. R4B-05 — zero output

Located the schema conditional requiring `stdout_byte_count` minimum 1 for
`FINAL` + `NONE` + the four required-output classes, and the matching semantic
rule at `validate_runtime.py:688-694`.

Constructed schema-valid "success" records with `stdout_byte_count=0` for each
class and validated them against `#/definitions/result_record`. All four
required-output classes were rejected specifically at `['stdout_byte_count']`;
`TEXT`, `NONE`, and `SUBMITTED_SCRIPT` correctly passed that rule. The
adversarial construction the brief asked for therefore fails, as required.

Verdict: VERIFIED.

## H. R4B-06 — per-case record

Enumerated the 42 required fields of `case_runtime_validation_record` and
confirmed every item in the R4D instruction is present. Read semantic
enforcement (`validate_runtime.py:1015-1071`), bundle dereferencing
(`:3062-…`), the precondition gate (`:3458-3463`), and
`_resolve_evidence_reference` (`:2899-2930`).

Ran twelve adversarial mutations against a valid `MATCHED` baseline obtained
from the test module's `case_runtime_record` helper; all twelve were rejected,
covering incomplete evidence, offline mode claims, observation drift, flipped
idempotency, corpus/artifact hash drift, nulled diff and second-run references,
and a `MISMATCHED` record with no actual mismatch.

Confirmed dangling references are rejected via `candidate.is_file()`, traversal
and symlink escapes are rejected, and cross-case supporting evidence is rejected
explicitly. Confirmed case 07's locked defect expectation is modelled correctly.

Verdict: VERIFIED.

## I. R4B-07 — redaction

Read `SecretRedactor` (`:1522-1616`) and `StreamingExactRedactor` (`:1622-1688`).

Probed empty, 1-, 3-, and 7-character generic secrets (all rejected) and the
8-character boundary (accepted). Verified overlapping registered secrets redact
longest-first with both erased, and that ordinary short text is preserved.
Confirmed `LIVE_SQL_CREDENTIAL_MINIMUM_LENGTH == 32` and that the generated SA
password is 49 characters. Chunk-boundary redaction verified across ten split
sizes (1–999 bytes) with no fragment surviving.

Confirmed test secrets are per-run generated values, not real credentials.

Verdict: VERIFIED.

## J. Test quality

Offline suites run, no Docker/sqlcmd/SQL/API:

~~~text
python evals/draft/validation/tests/test_runtime_harness.py           -> Ran 88 tests  OK
python evals/draft/validation/tests/test_runtime_live_orchestration.py -> Ran 19 tests  OK
powershell.exe -File evals/draft/validation/validate_runtime.ps1      -> Ran 107 tests OK, EXITCODE=0
    (PowerShell 5.1.26100.9278, Desktop edition)
python evals/draft/validation/validate_runtime.py                     -> exit 0
    RUNTIME_HARNESS_SELF_CHECK: PASS ; PENDING_FIXED_CASES: 9
    DOCKER_SQL_SQLCMD_API_EXECUTION: NOT_INVOKED
python evals/draft/validation/validate_draft.py                       -> exit 1
    VALIDATION_ERROR: jsonschema version must be 4.26.0; found 4.25.1
~~~

**107/107 confirmed**, matching the claimed count. Count was not relied upon
alone: each safety property was independently re-derived by the in-memory probes
above rather than trusting the test helpers as oracles.

The `validate_draft.py` failure is a local environment pin mismatch, not an R4C
regression — that file is unchanged in the reviewed diff. Recorded as an
observation in the review, not as a finding.

Superficially-mocked safety properties: none among those the brief named. The
pre-gate launch count, contamination prevention, `finally` cleanup, evidence
persistence before raise, per-case record completeness, and authorization
refusal were each independently reproduced. The one genuine coverage limitation
— the concrete adapter being unexercised — is recorded as finding R4D-01.

## K/L. Findings and decision

Two findings: 0 P0, 0 P1, 2 P2, 0 P3.

- **R4D-01** (P2) — `ConcreteProductionAdapter` (~2200 lines) is unexercised by
  any test; only fake adapters are injected. Not a safety-gate bypass; a
  first-attempt-success and diagnostic risk. Not blocking live retry; blocking
  freeze.
- **R4D-02** (P2) — the two outer handlers at `validate_runtime_live.py:3439`
  and `:3624` bind `exc` but discard it, losing the exception type that
  `_invoke` otherwise preserves. Fail-closed behavior is unaffected. Not
  blocking live retry; blocking freeze.

No finding was manufactured. Both R4B P1 findings are closed.

Final statuses recorded in `reviews/07_R4C_TARGETED_REVIEW.md`:

- R4C_TARGETED_REVIEW: **PASS**
- LIVE_SQL_BEHAVIOR: NOT REVIEWED — AUTHORIZED EXECUTION REQUIRED
- CORPUS_LABEL_STATUS: DRAFT_UNREVIEWED
- FROZEN_CORPUS: NOT READY
- PRODGUARD_IMPLEMENTATION: NOT AUTHORIZED

Handoff: **READY FOR AUTHORIZED SQL RETRY** (P0 = 0 and P1 = 0).

## M. Pre-commit boundary verification

~~~text
git diff -- evals/draft   -> (empty; evals/draft unchanged)
git status --short        -> ?? reviews/07_R4C_TARGETED_REVIEW.md
                             ?? trajectories/review/PHASE_R4D_CLAUDE_CODE.md
~~~

Only the two permitted review files were created. Committed with
`docs(review): verify R4C runtime harness remediation`.
