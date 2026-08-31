# ProdGuard SQL — Codex remediation dispositions for the independent harness review

**Recorded:** 2026-08-30 (America/New_York)
**Phase:** R4C — offline harness remediation
**Starting commit:** `b1dca71b6390d6dcbf677ff17019cdcc97c62abb`
**Source review:** `reviews/05_HARNESS_INDEPENDENT_REVIEW.md`
**Source trajectory:** `trajectories/review/PHASE_R4B_CLAUDE_CODE.md`

## Review provenance and limits

The R4B audit is accepted for remediation use. It was a static, offline,
independent-model review by Claude Code. It was not a qualified-human or DBA
review, it did not review the official hackathon PDF, and it does not replace
the qualified-human approval gate before SQL execution. Any earlier Codex PDF
review is separate evidence.

The R3 snapshot failure's root cause remains **UNKNOWN**. Neither the R4B audit
nor this remediation attributes it to `FOR JSON`, sqlcmd formatting, Docker,
SQL Server, authentication, encoding, query syntax, output parsing, or another
unproved cause. R4C makes no live-behavior or corpus-result claim.

All seven findings are **ACCEPTED**. The reviewed severity distribution is
unchanged: **0 P0, 2 P1, 4 P2, and 1 P3**.

| Finding | Severity | Disposition | Live validation still required |
|---|---:|---|---|
| R4B-01 | P1 | ACCEPTED | YES |
| R4B-02 | P1 | ACCEPTED | YES |
| R4B-03 | P2 | ACCEPTED | YES |
| R4B-04 | P2 | ACCEPTED — static policy defined, `LIVE_VALIDATION_REQUIRED` | YES |
| R4B-05 | P2 | ACCEPTED | No for static closure; yes for later end-to-end use |
| R4B-06 | P2 | ACCEPTED | No for schema closure; yes to populate genuine records |
| R4B-07 | P3 | ACCEPTED | NO |

## R4B-01 — Sentinel payload line-joining silently corrupts string values

- **Severity:** P1
- **Affected files/cases:** `validate_runtime.py`, the runtime evidence schema,
  and runtime harness tests; all snapshot-backed pending cases.
- **Disposition:** **ACCEPTED**.
- **Rationale:** Removing line breaks from raw JSON cannot distinguish physical
  sqlcmd wrapping from data. It can silently change a string and its state hash.
- **Exact remediation:** The fixed query converts the complete `nvarchar(max)`
  JSON document to `varbinary(max)` and emits exactly one fixed
  `__PRODGUARD_HEX_BEGIN__...__PRODGUARD_HEX_END__` envelope. The parser accepts
  only ASCII hexadecimal plus physical ASCII whitespace inside that envelope,
  requires exactly one ordered sentinel pair and no non-whitespace surrounding
  content,
  removes only transport whitespace, rejects odd or invalid hex, decodes bytes
  strictly as UTF-16LE, then performs strict duplicate-key JSON parsing. Actual
  LF/CRLF characters in decoded string values are preserved. Canonicalization
  occurs only after parsing.
- **Files changed:** `evals/draft/validation/validate_runtime.py`,
  `evals/draft/validation/runtime_evidence.schema.json`,
  `evals/draft/validation/tests/test_runtime_harness.py`.
- **Tests added:** LF and CRLF preservation and distinct hashes versus joined
  text; Unicode; empty array; uppercase/lowercase hex; wrapping at arbitrary hex
  positions; missing/reversed/duplicate sentinels; invalid and odd hex;
  corrupted UTF-16LE; truncated JSON; duplicate JSON keys.
- **Validation evidence:** Recorded in the R4C trajectory after the final
  offline run.
- **Live validation required:** **YES.** The pinned sqlcmd/container path must
  prove the envelope survives the real output pipeline before reliance.

## R4B-02 — Live stop-condition sequence and cleanup are unimplemented and unwired

- **Severity:** P1
- **Affected files/cases:** the live orchestration entry point and its fake-
  adapter tests; all nine pending cases.
- **Disposition:** **ACCEPTED**.
- **Rationale:** Inert factories and readiness helpers do not protect a live run
  unless one caller enforces every gate before submitted SQL and always cleans
  up independently.
- **Exact remediation:** Add a no-argument fixed-corpus live entry point gated
  before adapter construction by the exact non-secret checkpoint
  `PRODGUARD_CORPUS_EXECUTION_APPROVED=R4D`. It exposes no connection, image,
  context, container, database, case, or SQL-path argument. The caller wires the
  complete 16-step run sequence and all 17 step-12 case substeps for exactly the
  nine fixed `PENDING` cases, calls `require_sqlcmd_identity_ready` immediately before
  authentication, aborts the whole run on any failed gate or corrupt evidence,
  and performs owned-container cleanup plus residue verification in the outer
  `finally`. Metadata update is allowed only after nine complete `MATCHED`
  records. The concrete adapter is fixed to the pinned context/image/container,
  disposable synthetic database, internal `sa` identity, committed corpus, and
  durable command/evidence machinery.
- **Files changed:** `evals/draft/validation/validate_runtime_live.py`,
  `evals/draft/validation/tests/test_runtime_live_orchestration.py`, plus shared
  runtime primitives in `evals/draft/validation/validate_runtime.py`.
- **Tests added:** exact success order; authorization before adapter creation;
  all 15 named pre-execution failures with zero submitted-script launches;
  direct identity-readiness ordering; exception containment; no continuation
  after a case failure; cleanup and residue behavior after success/failure;
  fixed configuration and argument refusal.
- **Validation evidence:** Recorded in the R4C trajectory.
- **Live validation required:** **YES.** R4C does not invoke the entry point or
  establish Docker, SQL Server, sqlcmd, authentication, cleanup, or residue
  behavior.

## R4B-03 — Row-order check uses Python ordinal collation, not SQL Server collation

- **Severity:** P2
- **Affected files/cases:** snapshot parser/state records and tests; especially
  the string-key tables in cases 02 and 12.
- **Disposition:** **ACCEPTED**.
- **Rationale:** Python string tuple ordering is not SQL Server collation
  ordering and cannot be used to reject an authoritative `ORDER BY` result.
- **Exact remediation:** Fixed snapshot SQL retains explicit stable `ORDER BY`.
  The parser preserves returned row order and rejects exact duplicate stable-key
  tuples. Python monotonic checking remains only for all-integer stable keys.
  Canonicalization preserves server order. A completed per-case record retains
  the observed database collation; no claim is made that Python reproduces it.
- **Files changed:** `evals/draft/validation/validate_runtime.py`,
  `evals/draft/validation/validate_runtime_live.py`,
  `evals/draft/validation/runtime_evidence.schema.json`, and both runtime test
  modules.
- **Tests added:** punctuation/case variants preserve their returned order;
  reversed string order is not re-sorted or rejected; exact duplicates remain
  invalid; reversed numeric keys remain invalid.
- **Validation evidence:** Recorded in the R4C trajectory.
- **Live validation required:** **YES**, to retain the actual database
  collation and observe its `ORDER BY` behavior.

## R4B-04 — `-r1` routes server messages to stderr, which the parser rejects wholesale

- **Severity:** P2, `LIVE_VALIDATION_REQUIRED`
- **Affected files/cases:** command-output policy, parsers, live orchestration,
  and tests for every command class.
- **Disposition:** **ACCEPTED — static policy defined,
  `LIVE_VALIDATION_REQUIRED`**.
- **Rationale:** The review identified a real interaction but static evidence
  cannot establish the pinned ODBC sqlcmd client's live stdout/stderr behavior.
- **Exact remediation:** Keep `-r1` and the ODBC identity/readiness gate. Define
  purpose-specific policy: snapshot commands require exit 0, nonempty valid hex
  stdout, and empty stderr; submitted scripts retain stderr for fixed
  expected-error comparison and never feed it to snapshot parsing;
  pre/postcondition scalar commands require exit 0, parseable retained scalar
  output, and empty stderr unless a contract explicitly says otherwise; the
  authentication smoke requires its fixed retained result; sqlcmd identity/help
  uses its dedicated retained-output parser rather than snapshot rules.
- **Files changed:** `evals/draft/validation/validate_runtime.py`,
  `evals/draft/validation/validate_runtime_live.py`, the runtime schema, and
  both runtime test modules.
- **Tests added:** policy mapping; snapshot/scalar/authentication stderr
  rejection; retained submitted-script stderr; dedicated identity parsing; no
  cross-use of submitted stderr as snapshot input.
- **Validation evidence:** Recorded in the R4C trajectory.
- **Live validation required:** **YES.** No claim is made that `-r1` behavior is
  live-verified.

## R4B-05 — Successful output-producing results can retain zero bytes

- **Severity:** P2
- **Affected files/cases:** result schema, runner semantics, companion-record
  validation, and tests.
- **Disposition:** **ACCEPTED**.
- **Rationale:** A zero-byte capture cannot prove a successful snapshot,
  identity, scalar condition, or authentication result. Cleanup commands may
  legitimately produce no output, so a global stdout rule would be incorrect.
- **Exact remediation:** Bind every result to its companion command's
  `expected_output_type`. Successful snapshot, SQLCMD-help, scalar-result, and
  authentication-smoke commands require retained nonzero stdout; snapshot,
  scalar, and authentication results require their fixed parser success, while
  help output is interpreted through its separate `SQLCMD_IDENTITY` record and
  readiness gate. Missing required output finalizes as
  `OUTPUT_CAPTURE_FAILED`. Submitted DML and explicitly defined silent
  cleanup/control purposes may have empty stdout only when their separate state
  or follow-up evidence is complete; the generic text category is not itself a
  claim that every text-producing purpose may be silent.
- **Files changed:** `evals/draft/validation/validate_runtime.py`,
  `evals/draft/validation/validate_runtime_live.py`,
  `evals/draft/validation/runtime_evidence.schema.json`, and both runtime test
  modules.
- **Tests added:** schema and semantic rejection of zero-output success for each
  required-output class; allowed zero output for optional-output operations;
  command/result output-type mismatch rejection.
- **Validation evidence:** Recorded in the R4C trajectory.
- **Live validation required:** **NO** for this static invariant.

## R4B-06 — No per-case runtime-validation record exists

- **Severity:** P2
- **Affected files/cases:** runtime evidence schema/semantics, bundle validator,
  live record creation, and all nine pending cases.
- **Disposition:** **ACCEPTED**.
- **Rationale:** Unbound command and snapshot files cannot support a final case
  classification or prove both runs and all contract conditions are complete.
- **Exact remediation:** Add strict schema version 1.1
  `CASE_RUNTIME_VALIDATION` records with every required field from the R4C
  instruction, fixed corpus/image/artifact hashes, SQL/sqlcmd identity,
  precondition/snapshot/first-run/postcondition/diff/second-run references,
  idempotency and expected/observed runtime observations, supporting artifacts,
  and one of `MATCHED`, `MISMATCHED`, or `BLOCKED_BY_INFRASTRUCTURE`. Semantic
  and dereferencing validation bind references to the same case, require final
  command/results, exact condition order, all target tables and phases, both
  submitted runs, both diffs, matching live identity, and explicit blocking
  evidence. `MATCHED` requires live complete evidence, fixed expected
  condition outcomes, expected observations, and the expected idempotency
  result. In particular, case 07 may be correctly classified `MATCHED` only
  while its actual idempotency result is `MISMATCHED`, because the locked defect
  expectation is a second-run state change. A case-level `MISMATCHED` must
  retain a real mismatch against those fixed expectations.
- **Files changed:** `evals/draft/validation/runtime_evidence.schema.json`,
  `evals/draft/validation/validate_runtime.py`,
  `evals/draft/validation/validate_runtime_live.py`, and runtime tests.
- **Tests added:** valid blocked/matched shapes and complete bundles; wrong
  corpus/artifact hashes; expected-observation mismatch; offline `MATCHED`;
  missing/wrong-case/non-final condition, snapshot, command, and diff evidence;
  invalid blocking references.
- **Validation evidence:** Recorded in the R4C trajectory.
- **Live validation required:** **NO** to close representability and static
  reference integrity. **YES** before any genuine record or result is claimed.

## R4B-07 — Arbitrarily short secrets can over-redact evidence

- **Severity:** P3
- **Affected files/cases:** generic and live-SQL redaction registration plus
  streaming redaction tests.
- **Disposition:** **ACCEPTED**.
- **Rationale:** Treating a one-character value as a global secret can erase
  unrelated evidence and destroy its meaning.
- **Exact remediation:** Reject empty generic values and values shorter than
  eight characters unless they match an explicitly registered high-confidence
  credential format. Require at least 32 characters for the generated live SQL
  credential. Keep path replacement as a separate typed channel. Sort exact
  replacements longest-first and defer a shorter match at a chunk boundary when
  it may be the prefix of a longer registered secret.
- **Files changed:** `evals/draft/validation/validate_runtime.py`,
  `evals/draft/validation/validate_runtime_live.py`, and both runtime test
  modules.
- **Tests added:** empty/one-character/short-value rejection; accepted boundary
  and high-confidence formats; 32-character SQL minimum; overlapping values;
  chunk-boundary redaction; ordinary evidence remains intact.
- **Validation evidence:** Recorded in the R4C trajectory.
- **Live validation required:** **NO**.

## Closure state

The exact commands, exit codes, dependency versions, old/new/total test counts,
schema self-validation, metadata validation, privacy scan, fixed-corpus digest,
and changed-file boundary are recorded in
`trajectories/build/PHASE_R4C_CODEX_HARNESS_REMEDIATION.md` after the final
offline validation pass.

R4C deliberately leaves hexadecimal transport, live sequencing, real collation,
`-r1` routing, SQL Server/sqlcmd identity, authentication, cleanup, and residue
behavior as `LIVE_VALIDATION_REQUIRED`. All labels remain
`DRAFT_UNREVIEWED`; SQL-backed execution validation remains `PENDING`;
`evals/frozen` remains absent; and no ProdGuard product component is added.
