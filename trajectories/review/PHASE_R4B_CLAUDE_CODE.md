# Phase R4B — independent harness review trajectory (Claude Code)

**Recorded:** 2026-08-30 (America/New_York)

**Reviewer:** Claude Code (independent-model review substitution)

**Starting commit:** `d010a58b7c470daee8c9d8bb4b05da39bacb359f`

**Branch:** `main`

**Output:** `reviews/05_HARNESS_INDEPENDENT_REVIEW.md`

This trajectory records the review process and observations. It contains no
private chain-of-thought.

## Exact instruction received

The reviewer was assigned **PHASE R4B — INDEPENDENT HARNESS REVIEW**, a
read-only engineering review of the fixed-corpus SQL Server
snapshot/runtime-validation harness created in Phase R4A, scoped to
`C:\DEV\ProdGuardSQL`.

Prohibited by the instruction: modifying any existing source file; modifying any
case, contract, seed, label, schema, manifest, or review; running Docker;
running sqlcmd; contacting SQL Server or LocalDB; executing submitted T-SQL;
calling OpenAI or another model API; running the baseline; implementing
ProdGuard product code; creating `evals/frozen`; changing Git history.

Permitted creations, exactly two files:

1. `reviews/05_HARNESS_INDEPENDENT_REVIEW.md`
2. `trajectories/review/PHASE_R4B_CLAUDE_CODE.md`

The instruction defined thirteen review sections (A–O): starting-state
verification; reading all governing material; command-evidence lifecycle
(13 properties); secret handling; fixed-corpus containment; snapshot query
generation; snapshot parsing; sqlcmd readiness gate; offline test quality
(all 65 tests); evidence-schema consistency; future live-execution stop
conditions; findings with a P0–P3 severity scale and a fixed per-finding record
format; the required final decision with five status lines and exactly one
handoff line; the review trajectory; and boundary verification plus commit.

The instruction further directed that the R3 snapshot root cause remains
UNKNOWN and must not be attributed to `FOR JSON`, sqlcmd, parsing, Docker,
authentication, encoding, query syntax, or formatting without direct retained
evidence; that concerns unprovable by static inspection be marked
`LIVE_VALIDATION_REQUIRED` rather than claimed as failures; and that findings
not be manufactured merely to produce a nonempty review.

## Starting-state verification

| Check | Result |
|---|---|
| `git status --short --branch` | `## main`, clean |
| `git branch --show-current` | `main` |
| `git rev-parse HEAD` | `d010a58b7c470daee8c9d8bb4b05da39bacb359f` |
| `git show --stat HEAD` | 6 files, 6635 insertions, 0 deletions |

R4A was confirmed to have created only the six declared files. Verified further:
12 ground-truth labels `DRAFT_UNREVIEWED`; nine cases `PENDING` (`01`, `02`,
`06`–`12`); three cases `NOT_REQUIRED` (`03`, `04`, `05`); `evals/` contains
only `draft`, so `evals/frozen` does not exist; no ProdGuard product
implementation present.

The review proceeded because the starting state matched expectations exactly.

## Files inspected

Governing material (read completely):

- `PRODGUARD_SPEC_V2_FINAL.md`
- `IMPLEMENTATION_HANDOFF.md`
- `docs/AMENDMENT_003_PREFLIGHT_DECOUPLING.md`
- `reviews/03_SQL_EXECUTION_VALIDATION.md`
- `reviews/04_SNAPSHOT_HARNESS_REPAIR.md`
- `trajectories/build/PHASE_R3_CODEX_SQL_VALIDATION.md`
- `trajectories/build/PHASE_R4A_CODEX_HARNESS_REPAIR.md`

Harness under review (read completely):

- `evals/draft/validation/validate_runtime.py` (2504 lines)
- `evals/draft/validation/validate_runtime.ps1` (57 lines)
- `evals/draft/validation/runtime_evidence.schema.json` (1327 lines)
- `evals/draft/validation/tests/test_runtime_harness.py` (1622 lines)

Corpus boundary material:

- `evals/draft/manifest.yaml`
- `evals/draft/schemas/manifest.schema.json`
- `evals/draft/schemas/deployment-contract.schema.json`
- `evals/draft/schemas/ground-truth.schema.json`
- `evals/draft/fixtures/schema.sql`
- `evals/draft/ground_truth/case_01.yaml` … `case_12.yaml`
- `evals/draft/fixtures/seeds/case_02.sql`, `case_12.sql`
- `evals/draft/cases/case_02.sql`, `case_12.sql`

## Commands used

Read-only Git inspection:

- `git status --short --branch`
- `git branch --show-current`
- `git rev-parse HEAD`
- `git show --stat --oneline --decorate HEAD`
- `git diff -- evals/draft/cases`
- `git diff -- evals/draft/contracts`
- `git diff -- evals/draft/seeds`
- `git diff -- evals/draft/ground_truth`
- `git diff -- evals/draft/validation`

Read-only filesystem inspection: `find`, `ls`, `wc -l`, `grep`, `sed -n`, `cat`.

Offline harness execution (no external contact):

- `python evals/draft/validation/validate_runtime.py` → exit `0`
  (`RUNTIME_HARNESS_SELF_CHECK: PASS`, `PENDING_FIXED_CASES: 9`,
  `DOCKER_SQL_SQLCMD_API_EXECUTION: NOT_INVOKED`)
- `python evals/draft/validation/tests/test_runtime_harness.py` →
  `Ran 65 tests in 10.211s … OK`

Read-only in-memory probes via `python -c`, importing the harness module and
calling pure functions only (no subprocess launch, no network, no Docker):

- Recomputed the fixed-corpus normalized SHA-256 and compared it to the pinned
  digest; enumerated the 53 covered paths and checked that every entry in
  `ALLOWED_COMMITTED_SQL_PATHS` is inside the digest set.
- Rendered `FutureCommandFactory.sqlcmd_snapshot_argv` and inspected all 31
  argv elements for password material and option correctness.
- Exercised `parse_snapshot_output` against: a line break inside a JSON string
  value; a 70 KB payload wrapped at 65535; trailing newline, trailing spaces,
  leading blank line, and CRLF; and stderr carrying an informational SQL message.
- Exercised `_snapshot_rows_issue` for case-insensitive ordering, punctuation
  ordering (`AB` vs `A_B`), case-only duplicate keys, and a `null` column value.
- Exercised `SecretRedactor` with a two-character secret against
  representative SQL output.
- Exercised `build_sqlcmd_identity_record` with ODBC-marker, go-sqlcmd,
  both-marker, and neither-marker probe text; and `_sqlcmd_option_is_listed`
  against `-r[0|1]`, `-r [0|1]`, bare `-r`, `-r 0|1`, and `-r[0]`.
- Exercised `build_future_docker_child_environment` with provider keys and
  Docker host/context overrides present in the parent environment, with and
  without an SA password.
- Exercised `FutureCommandFactory.snapshot_command_spec` with a `NOT_REQUIRED`
  case, an unknown case, and a cross-case table pairing.
- Exercised `validate_runtime_record` against a constructed `FINAL` result
  record claiming success with zero retained output bytes.
- Enumerated the evidence schema's `oneOf` variants, definitions, and enums.

## Tests inspected

All **65** tests were enumerated by name and read, rather than trusting the
R4A summary table. The count was independently confirmed as 65 distinct
`def test_` methods across 10 test classes, with no duplicates inflating the
total, and the suite was reproduced independently (`OK`).

Per-class inspection: `DurableCommandTests` (16), `SnapshotParserTests` (6),
`RedactionAndAtomicityTests` (12), `CanonicalizationAndQueryTests` (5),
`EvidenceBuilderTests` (3), `FutureCommandFactoryTests` (6),
`FixedCorpusBoundaryTests` (7), `OfflineEntrypointTests` (3),
`RuntimeEvidenceSchemaTests` (7). Test fakes (`FakeProcess`,
`WaitAlwaysFailsProcess`, `WaitEmptyFailsProcess`, `ReadAlwaysFailsStream`,
`FixedLauncher`, `WriteFirstLauncher`, `CapturingRepositoryPythonLauncher`) were
read to assess mock realism.

The suite was assessed as genuinely behavioral rather than implementation-
asserting — `WriteFirstLauncher` in particular proves write-first ordering by
inspecting real filesystem state at launch time. Four missing negative cases and
one mock-realism limitation were recorded in the review.

## Findings

Seven findings: **0 P0**, **2 P1**, **4 P2**, **1 P3**.

| ID | Severity | Summary |
|---|---|---|
| R4B-01 | P1 | Sentinel payload line-joining silently corrupts string values containing a line break; parser reports PASS with a wrong canonical hash |
| R4B-02 | P1 | Live stop-condition sequence and cleanup unimplemented; `require_sqlcmd_identity_ready` has no production caller |
| R4B-03 | P2 | Row-order check uses Python ordinal collation, not SQL Server collation; latent under current seeds |
| R4B-04 | P2 | `-r1` routes server messages to stderr, which the parser rejects wholesale — LIVE_VALIDATION_REQUIRED |
| R4B-05 | P2 | Schema admits a "successful" result with zero retained output bytes |
| R4B-06 | P2 | No per-case runtime-validation record type in the evidence schema |
| R4B-07 | P3 | Redaction accepts arbitrarily short secret values, risking output corruption |

Sections assessed as passing: command-evidence lifecycle (all 13 properties
enforced); secret handling (aside from R4B-07); fixed-corpus containment
(including independently recomputed digest coverage); snapshot query generation;
and the sqlcmd readiness gate's internal logic.

No finding was manufactured. Several candidate concerns were investigated and
deliberately **not** raised after verification showed them to be non-issues:

- `INCLUDE_NULL_VALUES` versus the strict type-checker — every snapshot column
  in `fixtures/schema.sql` is `NOT NULL`, so no null can legally appear.
- Payload rejoining as a whole — verified necessary and correct for
  width-wrapped output, so only the string-internal case was raised.
- `MSSQL_SA_PASSWORD` allowlist incompatibility — verified compatible via
  `_fixed_environment_names`.
- `SQLCMDPASSWORD` in retained argv — verified derived inside the container by
  the wrapper; only wrapper script text is retained.
- Redirection to a host SQL Server instance — verified unreachable given
  `--network none` plus pinned `--context`.

## Limitations

1. This is **not** a qualified-human review and **not** a DBA review. It does
   not discharge the qualified-human execution-approval gate, the independent
   label review, or DBA sign-off on T-SQL semantics.
2. The review is static and offline. No live SQL Server behavior was observed,
   so no statement here establishes runtime behavior.
3. The R3 snapshot root cause remains **UNKNOWN**. This review makes no
   attribution to `FOR JSON`, sqlcmd, parsing, Docker, authentication, encoding,
   query syntax, or formatting.
4. Eight items were explicitly recorded as `LIVE_VALIDATION_REQUIRED` unknowns
   rather than defects.
5. Correctness of the SQL Server collation claim underlying R4B-03 is based on
   documented default `SQL_Latin1_General_CP1_CI_AS` behavior, not on live
   observation; the finding is therefore scoped as latent and non-blocking for
   the next attempt.
6. Test assessment covers the code as written; it cannot rule out defects that
   would only appear under real pipe backpressure, which the mocks do not model.

## Execution-boundary confirmation

Confirmed for the entire review:

- **Docker:** NOT INVOKED
- **sqlcmd:** NOT INVOKED
- **SQL Server / LocalDB:** NOT CONTACTED
- **Submitted case T-SQL:** NOT EXECUTED
- **OpenAI or other model API:** NOT CALLED
- **Baseline:** NOT RUN
- **ProdGuard product code:** NOT IMPLEMENTED
- **`evals/frozen`:** NOT CREATED
- **Git history:** NOT CHANGED

The only processes launched were the repository Python interpreter running the
R4A offline self-check and the R4A offline unit-test suite, both of which the
harness structurally prevents from launching Docker or sqlcmd
(`OFFLINE_EXECUTABLE_REFUSED`).

No existing file was modified. Exactly two new files were created.

## Final handoff

READY FOR CODEX R4B REMEDIATION
