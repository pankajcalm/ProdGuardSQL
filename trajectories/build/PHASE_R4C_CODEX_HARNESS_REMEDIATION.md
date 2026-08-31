# Phase R4C — Codex harness remediation trajectory

**Recorded:** 2026-08-30 (America/New_York)

**Phase:** R4C — remediate independent harness review

**Starting commit required:** `b1dca71b6390d6dcbf677ff17019cdcc97c62abb`

**Required branch:** `main`

**Execution mode:** OFFLINE remediation only

## Exact instruction received

The complete human instruction is preserved below verbatim.

~~~text
Continue ProdGuard SQL in:

C:\DEV\ProdGuardSQL

PHASE R4C — REMEDIATE INDEPENDENT HARNESS REVIEW

This is an OFFLINE remediation phase.

Do not:

- start Docker;
- run docker commands;
- invoke sqlcmd;
- contact SQL Server or LocalDB;
- execute submitted T-SQL;
- call OpenAI or another model API;
- run the baseline;
- implement ProdGuard product detectors, parser, analysis agent, product sandbox
  executor, verifier, report generator, or UI;
- modify any evaluation case, contract, seed, label, taxonomy, severity,
  disposition, or line range;
- create evals/frozen.

The runtime validation harness remains evaluation-corpus infrastructure only.

============================================================
A. STARTING STATE
============================================================

Run:

git status --short --branch
git branch --show-current
git rev-parse HEAD

Expected:

branch: main
HEAD: b1dca71b6390d6dcbf677ff17019cdcc97c62abb
clean working tree

If any expectation fails:

- do not clean/reset/stash;
- report R4C_BLOCKED;
- stop.

Read completely:

- reviews/05_HARNESS_INDEPENDENT_REVIEW.md
- trajectories/review/PHASE_R4B_CLAUDE_CODE.md
- reviews/04_SNAPSHOT_HARNESS_REPAIR.md
- evals/draft/validation/validate_runtime.py
- evals/draft/validation/validate_runtime.ps1
- evals/draft/validation/runtime_evidence.schema.json
- evals/draft/validation/tests/test_runtime_harness.py
- PRODGUARD_SPEC_V2_FINAL.md
- docs/AMENDMENT_003_PREFLIGHT_DECOUPLING.md

Identify all seven review findings exactly from the review file:

R4B-01 through R4B-07.

============================================================
B. DISPOSITION ALL SEVEN FINDINGS
============================================================

Create:

reviews/06_CODEX_HARNESS_REMEDIATION.md

For every finding record:

- finding ID;
- severity;
- ACCEPTED / REJECTED / DEFERRED;
- rationale;
- exact remediation;
- files changed;
- tests added;
- whether live validation is still required.

Presume R4B-01 and R4B-02 ACCEPTED unless direct code evidence proves the
review factually incorrect.

Do not silently fix findings.

============================================================
C. R4B-01 — REPLACE AMBIGUOUS RAW-JSON TRANSPORT
============================================================

Do not attempt to distinguish sqlcmd line wrapping from semantically meaningful
line breaks by heuristic.

Replace the raw JSON sentinel protocol with a hexadecimal transport envelope.

Generated snapshot query must logically perform:

SET NOCOUNT ON;

DECLARE @snapshot nvarchar(max) =
(
    SELECT <explicit fixed columns>
    FROM <fixed approved table>
    ORDER BY <fixed stable keys>
    FOR JSON PATH, INCLUDE_NULL_VALUES
);

DECLARE @payload varbinary(max) =
    CONVERT(varbinary(max), COALESCE(@snapshot, N'[]'));

SELECT
    N'__PRODGUARD_HEX_BEGIN__'
    + CONVERT(varchar(max), @payload, 2)
    + N'__PRODGUARD_HEX_END__';

Requirements:

- use only fixed approved tables and columns;
- no SELECT *;
- retain stable ORDER BY;
- retain exact query bytes and SHA-256;
- sentinel names are fixed constants;
- accept uppercase or lowercase hexadecimal only if explicitly normalized;
- whitespace inserted by physical sqlcmd line wrapping inside the HEX region may
  be removed;
- no non-whitespace, non-hex character inside the envelope is accepted;
- require exactly one begin sentinel and one end sentinel;
- reject reversed, missing or duplicate sentinels;
- reject odd-length hex;
- decode hex to bytes;
- decode bytes explicitly as UTF-16LE;
- reject invalid UTF-16;
- JSON-decode only after successful UTF-16LE decoding;
- reject duplicate JSON object keys;
- preserve actual newline characters contained in JSON string values;
- canonicalize only after parsing.

The parser must never remove newline characters from the decoded JSON content.

Add a regression containing a database string conceptually equal to:

Line one
Line two

The resulting parsed value must contain the newline and its canonical hash must
differ from:

Line oneLine two

Also test:

- CRLF content;
- LF content;
- Unicode content;
- empty array;
- sqlcmd physical wrapping across arbitrary hex positions;
- invalid hex;
- odd hex;
- corrupted UTF-16;
- truncated payload.

Rename old JSON sentinel classifications where necessary rather than retaining
misleading names.

============================================================
D. R4B-02 — IMPLEMENT THE LIVE ORCHESTRATION PATH, BUT DO NOT RUN IT
============================================================

The independent review found that readiness functions/factories exist but no
real live caller currently sequences the safety gates.

Implement a fixed-corpus live orchestration entry point.

Suggested:

evals/draft/validation/validate_runtime_live.py

and, if needed:

evals/draft/validation/validate_runtime_live.ps1

It must:

- accept no arbitrary connection string;
- accept no arbitrary container name;
- accept no arbitrary image;
- accept no arbitrary database;
- accept no arbitrary case or SQL path;
- load exactly the fixed draft manifest;
- select exactly the nine PENDING cases;
- use the pinned Docker context;
- use the pinned image digest;
- use the fixed disposable container identity;
- use SA only inside that isolated synthetic corpus-validation container;
- never contact native SQL Server or LocalDB.

It must require an explicit non-secret execution authorization token:

PRODGUARD_CORPUS_EXECUTION_APPROVED=R4D

Absence or incorrect value must fail before Docker invocation.

This token is a human-checkpoint indicator, not a security credential.
It must be recorded as present/absent, never treated as proof of user identity.

Implement the complete sequence:

1. Verify repository/corpus hashes.
2. Verify Docker context.
3. Verify pinned image digest.
4. Verify no conflicting validation container.
5. Start exactly one isolated container.
6. Wait for readiness.
7. Record isolation metadata.
8. Prove sqlcmd executable identity/version/help.
9. Call require_sqlcmd_identity_ready.
10. Authenticate.
11. Recreate the fixed synthetic database.
12. For each of the nine PENDING cases:
    a. recreate/reset isolated case state;
    b. install shared schema;
    c. install committed seed;
    d. run every precondition;
    e. stop if any precondition mismatches;
    f. capture pre-state;
    g. validate retained evidence before submitted SQL;
    h. execute first run exactly as committed;
    i. capture post-state even after expected SQL failure;
    j. run postconditions;
    k. produce state diff;
    l. execute identical second run;
    m. capture second state;
    n. calculate idempotency result;
    o. create per-case runtime validation record;
    p. stop on infrastructure/evidence corruption;
    q. drop/recreate before next case.
13. Validate all runtime evidence.
14. Update only permitted execution-validation metadata when MATCHED.
15. Cleanup in finally.
16. Verify zero validation container/volume/network residue.

No live function is invoked during R4C.

============================================================
E. STOP CONDITIONS MUST BE ACTUALLY WIRED
============================================================

Offline tests must prove submitted case SQL cannot be invoked if any prior gate
fails:

- corpus digest mismatch;
- Docker context mismatch;
- image digest mismatch;
- isolation mismatch;
- sqlcmd executable absent;
- sqlcmd variant not approved;
- required option unsupported;
- authentication failure;
- database creation failure;
- schema installation failure;
- seed failure;
- precondition failure;
- pre-state capture failure;
- incomplete retained evidence;
- query hash mismatch.

Use a mocked/fake process adapter.

A test must prove that the submitted-script launch callback count remains ZERO
for every pre-execution failure above.

Also prove a failure in one case cannot continue into the next case using
possibly contaminated database state.

============================================================
F. R4B-03 — COLLATION / ORDER VALIDATION
============================================================

Do not independently re-sort string database keys using Python ordinal
semantics and then reject SQL Server's order.

SQL Server's ORDER BY result is the authoritative row ordering for the
snapshot.

Required behavior:

- generated SQL contains the fixed stable ORDER BY;
- parser preserves returned row order;
- stable key tuples must be unique;
- canonicalization preserves returned database order;
- Python may validate monotonic order only where semantics are guaranteed
  equivalent, such as numeric-only keys;
- do not claim Python case-sensitive ordinal comparison reproduces SQL Server
  CI_AS ordering.

Add regression cases with punctuation and case differences.

Document that exact live SQL Server collation behavior remains
LIVE_VALIDATION_REQUIRED.

============================================================
G. R4B-04 — -r1 / STDERR POLICY
============================================================

Do not silently remove -r1 merely to make tests pass.

Keep the proposed ODBC sqlcmd identity/readiness gate.

Define explicit command-output policies by command class:

SNAPSHOT COMMAND:
- exit 0 required;
- expected sentinel/hex payload required;
- unexpected stderr fails closed.

SUBMITTED SCRIPT:
- stderr may contain expected SQL Server error output;
- retain it;
- classify it through expected-error comparison;
- do not feed submitted-script stderr to snapshot parsing.

PRECONDITION / POSTCONDITION:
- exit 0 required unless contract explicitly defines another expected result;
- unexpected stderr fails closed.

SQLCMD IDENTITY/HELP:
- parse its retained output according to its dedicated schema rather than
  snapshot rules.

Record R4B-04 as:
ACCEPTED — static policy defined, LIVE_VALIDATION_REQUIRED.

Do not claim that -r1 live behavior has been verified.

============================================================
H. R4B-05 — SUCCESS WITH ZERO OUTPUT
============================================================

Do not globally require stdout for every successful command, since some Docker
cleanup operations legitimately produce no output.

Add semantic output requirements by command purpose.

At minimum:

- snapshot success requires nonzero retained stdout and valid HEX payload;
- sqlcmd identity success requires nonzero retained identity/help evidence;
- scalar pre/postcondition success requires parseable retained scalar output;
- authentication smoke success requires expected retained result;
- submitted DML may legitimately have empty stdout if its state evidence is
  separately captured.

A command whose expected output is required must not be representable as
complete/successful with zero corresponding evidence bytes.

Add negative schema/semantic tests.

============================================================
I. R4B-06 — PER-CASE RUNTIME VALIDATION RECORD
============================================================

Extend runtime_evidence.schema.json with an explicit per-case runtime-validation
record.

Required fields:

- record_type
- case_id
- corpus_commit
- corpus_digest
- image_digest
- sql_server_version
- sqlcmd_identity_record
- authentication_identity_category
- script_sha256
- seed_sha256
- contract_sha256
- ground_truth_sha256
- precondition_record_paths
- pre_state_record_paths
- first_run_command_record
- first_post_state_record_paths
- first_postcondition_record_paths
- first_state_diff_record
- second_run_command_record
- second_post_state_record_paths
- second_postcondition_record_paths
- second_state_diff_record
- idempotency_result
- expected_runtime_observations
- observed_runtime_observations
- runtime_classification:
    MATCHED
    MISMATCHED
    BLOCKED_BY_INFRASTRUCTURE
- supporting_artifact_paths
- created_at_utc

Semantic validator must ensure:

- MATCHED cannot exist with missing required first/second-run evidence;
- MATCHED cannot exist when any required precondition failed;
- MATCHED cannot exist with an incomplete snapshot;
- MISMATCHED retains complete evidence showing the mismatch;
- BLOCKED_BY_INFRASTRUCTURE identifies the blocking command/evidence record;
- hashes match the fixed corpus;
- record case ID matches all referenced case artifacts.

Add positive and negative tests.

============================================================
J. R4B-07 — REDACTION MINIMUM LENGTH
============================================================

Prevent pathological over-redaction from arbitrarily short registered secret
values.

For live SQL credentials generated by this harness, require minimum length 32.

For the generic redaction registry:

- reject empty values;
- reject values shorter than a documented safe minimum such as 8 characters,
  unless explicitly classified as a high-confidence credential format;
- never weaken redaction for actual generated SQL credentials;
- ensure overlapping secret values redact safely;
- preserve chunk-boundary redaction.

Add tests proving a one-character fake "secret" cannot erase ordinary evidence.

Document the tradeoff.

============================================================
K. RETEST ALL R4A + R4C BEHAVIOR
============================================================

All existing 65 tests must continue to pass.

Add new tests covering every accepted R4B finding.

Run:

- Windows PowerShell 5.1 runtime offline wrapper;
- direct Python tests;
- metadata validator;
- Python AST compilation;
- runtime evidence schema self-validation;
- privacy/credential scan;
- fixed-corpus digest validation.

No Docker/sqlcmd/SQL/API process may run.

Record:

OLD_TESTS: 65/65 PASS
NEW_TESTS: <actual>
TOTAL_TESTS: <actual>/<actual> PASS

Do not manufacture a target test count.

============================================================
L. PRESERVE CORPUS BOUNDARY
============================================================

Before commit verify:

git diff -- evals/draft/cases
git diff -- evals/draft/contracts
git diff -- evals/draft/seeds
git diff -- evals/draft/ground_truth

All must be empty.

All 12 labels remain:

status: DRAFT_UNREVIEWED

All nine applicable cases remain:

execution_validation: PENDING

evals/frozen must remain absent.

============================================================
M. DOCUMENTATION
============================================================

Update:

reviews/06_CODEX_HARNESS_REMEDIATION.md

Create:

trajectories/build/PHASE_R4C_CODEX_HARNESS_REMEDIATION.md

Do not modify the Claude Code review.

Record:

- all seven finding dispositions;
- changed files;
- protocol change from raw JSON to hexadecimal UTF-16LE transport;
- orchestration sequence;
- stop-condition wiring;
- stderr policy;
- ordering policy;
- per-case record schema;
- redaction policy;
- tests;
- remaining LIVE_VALIDATION_REQUIRED items;
- confirmation no Docker/SQL/API ran.

============================================================
N. COMMIT
============================================================

Run:

git diff --name-only
git status --short

Commit with:

test(eval): remediate independent runtime harness findings

Required final report:

- PASS or BLOCKED;
- branch;
- clean/dirty status;
- remediation commit hash;
- disposition of R4B-01 through R4B-07;
- files changed;
- old tests PASS count;
- new tests count;
- total tests result;
- PowerShell result;
- Python result;
- metadata-validator result;
- runtime-schema result;
- corpus-digest result;
- confirmation no Docker/sqlcmd/SQL/API ran;
- confirmation cases/contracts/seeds/labels unchanged;
- confirmation all 12 labels DRAFT_UNREVIEWED;
- confirmation all nine execution cases PENDING;
- confirmation evals/frozen absent;
- remaining LIVE_VALIDATION_REQUIRED items.

End exactly:

READY FOR CLAUDE CODE TARGETED R4C REVIEW

or

R4C REMEDIATION BLOCKED

Stop after commit and report.
~~~

## Starting-state gate

The required gate is:

- branch `main`;
- HEAD `b1dca71b6390d6dcbf677ff17019cdcc97c62abb`;
- clean working tree;
- no reset, clean, or stash if any check differs.

**Starting-state command/output evidence:** PASS. These commands were run before
any R4C edit and returned exactly:

~~~text
> git status --short --branch
## main

> git branch --show-current
main

> git rev-parse HEAD
b1dca71b6390d6dcbf677ff17019cdcc97c62abb
~~~

Exit code: `0`. The working tree was clean, the branch was `main`, and `HEAD`
matched the mandatory starting commit, so the R4C work gate opened. No reset,
clean, stash, amend, or history rewrite was performed.

## Review finding dispositions

All seven R4B findings are accepted. The full rationale and per-finding
remediation record belongs in `reviews/06_CODEX_HARNESS_REMEDIATION.md`.

| Finding | Severity | Disposition | Required closure |
|---|---|---|---|
| R4B-01 — Sentinel payload line-joining silently corrupts string values | P1 | ACCEPTED | Replace raw JSON transport with the mandated hexadecimal UTF-16LE envelope; offline regressions plus later live transport validation |
| R4B-02 — Live stop-condition sequence and cleanup are unimplemented and unwired | P1 | ACCEPTED | Implement the fixed live orchestrator and outer cleanup path without invoking either in R4C; prove gate ordering/refusal with fakes |
| R4B-03 — Row-order check uses Python ordinal collation, not SQL Server collation | P2 | ACCEPTED | Preserve server order, enforce unique keys, and restrict monotonic checks to equivalent numeric semantics; live collation remains unknown |
| R4B-04 — `-r1` routes server messages to stderr, which the parser rejects wholesale | P2 | ACCEPTED | Keep `-r1`; define output policy per command class; retain expected submitted-script errors separately; live behavior remains unverified |
| R4B-05 — Schema admits a "successful" result with zero retained output bytes | P2 | ACCEPTED | Enforce required output by command purpose without invalidating legitimately silent operations |
| R4B-06 — No per-case runtime-validation record type exists in the evidence schema | P2 | ACCEPTED | Add the exact required record fields, classifications, hashes, references, and completeness semantics |
| R4B-07 — Redaction accepts arbitrarily short secret values, risking output corruption | P3 | ACCEPTED | Require generated SQL credentials to be at least 32 characters; reject unsafe generic values below the documented threshold; preserve overlap/chunk safety |

## Exact changed-file boundary

R4C is limited to these eight evaluation-corpus runtime-harness and evidence
files:

- `evals/draft/validation/runtime_evidence.schema.json`;
- `evals/draft/validation/tests/test_runtime_harness.py`;
- `evals/draft/validation/tests/test_runtime_live_orchestration.py`;
- `evals/draft/validation/validate_runtime.ps1`;
- `evals/draft/validation/validate_runtime.py`;
- `evals/draft/validation/validate_runtime_live.py`;
- `reviews/06_CODEX_HARNESS_REMEDIATION.md`;
- `trajectories/build/PHASE_R4C_CODEX_HARNESS_REMEDIATION.md`.

No case, contract, seed, label, taxonomy, severity, disposition, or line range
changed. No live PowerShell wrapper was needed. `evals/frozen` remained absent.

## Required protocol and policy decisions

### Snapshot transport

The raw JSON sentinel transport is replaced by the fixed
`__PRODGUARD_HEX_BEGIN__` / `__PRODGUARD_HEX_END__` envelope. SQL Server
converts the `nvarchar(max)` JSON payload to `varbinary(max)` and then style-2
hex. The parser may remove physical whitespace only from the hex envelope,
validates the hexadecimal alphabet and even length, decodes bytes as UTF-16LE,
then parses strict JSON and canonicalizes. It never removes newlines from the
decoded JSON. Exact generated query bytes and SHA-256 remain evidence.

### Live orchestration

The live module is fixed-corpus only and accepts no arbitrary connection,
container, image, database, case, or SQL path. It requires
`PRODGUARD_CORPUS_EXECUTION_APPROVED=R4D` before any Docker invocation, records
only token presence/absence, and does not treat the token as authentication.
R4C implements but does not invoke the live path.

The required order is corpus verification; Docker context/image/conflict gates;
one isolated container; readiness/isolation evidence; sqlcmd identity and
`require_sqlcmd_identity_ready`; authentication; fixed database recreation;
then the exact nine-case reset/schema/seed/precondition/pre-state/evidence/
first-run/post-state/postcondition/diff/second-run/second-state/idempotency/
case-record sequence. Any infrastructure or evidence failure stops the run.
Each next case follows a drop/recreate boundary. Final evidence validation and
permitted metadata updates precede outer-`finally` cleanup and zero-residue
verification.

### Stop-condition wiring

Fake-adapter tests must prove that submitted-script launch count remains zero
after each of the fifteen named pre-execution failures and that one failed case
cannot continue into another on contaminated state. Factories or isolated gate
functions are insufficient unless the live sequencer is proved to call them in
the required order.

### Ordering

SQL Server's explicit fixed `ORDER BY` is authoritative. Parsed and canonical
rows preserve returned order; stable key tuples remain unique. Python monotonic
validation is retained only for key types with guaranteed equivalent semantics,
such as numeric-only keys. No ordinal Python comparison is represented as
SQL Server CI_AS collation. Actual collation behavior remains
`LIVE_VALIDATION_REQUIRED`.

### Command-output and stderr policy

- Snapshot commands require exit zero, nonempty valid hex evidence, and empty
  unexpected stderr.
- Submitted scripts retain stderr separately and compare expected SQL Server
  errors to the fixed contract; their stderr never enters snapshot parsing.
- Preconditions and postconditions require exit zero unless the fixed contract
  explicitly states otherwise; unexpected stderr blocks.
- sqlcmd identity/help uses its dedicated retained-evidence parser.
- `-r1` is not removed to satisfy offline tests, and its actual behavior is not
  claimed as verified.
- Output-required command purposes cannot be complete successes with zero
  corresponding evidence. Silent DML/cleanup remains representable when
  separate state evidence supplies the proof.

### Per-case runtime evidence

The schema gains the required per-case record with corpus/image/runtime
identity; artifact hashes; precondition, two-run, snapshot, postcondition,
diff, and idempotency references; expected and observed runtime facts; support
paths; UTC creation time; and exactly `MATCHED`, `MISMATCHED`, or
`BLOCKED_BY_INFRASTRUCTURE`. Cross-record semantics prevent `MATCHED` with any
missing, incomplete, failed, hash-mismatched, or wrong-case evidence;
`MISMATCHED` must retain complete mismatch evidence; infrastructure blocking
must identify its command/evidence record.

### Redaction

Generated live SQL credentials retain the minimum length of 32. The generic
registry rejects empty values and values shorter than its documented safe
minimum unless a value matches an explicitly high-confidence credential format.
Overlapping values use safe longest-match behavior, and exact-value redaction
continues across stream chunk boundaries. A one-character registered value must
fail rather than erase ordinary output. Path tokenization remains a separate
non-secret replacement channel.

## Root-cause and review limitations

The R3 snapshot root cause remains **UNKNOWN**. R4C must not attribute it to
`FOR JSON`, sqlcmd, parsing, Docker, authentication, encoding, query syntax,
formatting, or any other mechanism without retained evidence.

The R4B review was a static, offline independent-model substitution performed
by Claude Code. It was not a qualified-human review and not a DBA review; it
does not discharge the human execution-approval, independent label-review, or
DBA gates. It did not review the official hackathon PDF, and later records must
not imply that it did. No R4C offline result establishes live SQL Server,
sqlcmd, Docker, collation, stderr-routing, or pipe behavior.

## Actions and boundary record

- The seven findings were extracted from the complete R4B review and accepted.
- The remediation disposition document and this trajectory are within the
  permitted documentation boundary.
- The exact original instruction was obtained through one explicitly
  authorized read-only attachment retrieval.
- The implementation was split into the shared core/schema/tests and a guarded
  live-orchestration module/tests, then reconciled before the combined gate.
- No Docker command, sqlcmd, SQL Server/LocalDB contact, submitted T-SQL,
  external model API, baseline, or ProdGuard product implementation occurred.

## Validation evidence

### Runtime and unit tests

Direct combined command:

~~~text
.\.venv\Scripts\python.exe -B -m unittest discover -s .\evals\draft\validation\tests -p 'test_*.py' -v
----------------------------------------------------------------------
Ran 107 tests in 64.082s

OK
EXIT_CODE: 0
~~~

The verbose stream named every test and reported `ok`. The current modules
contain 88 core/schema tests and 19 guarded live-orchestration tests.

Direct offline self-check:

~~~text
.\.venv\Scripts\python.exe -B .\evals\draft\validation\validate_runtime.py
RUNTIME_HARNESS_MODE: R4C_OFFLINE_ONLY
LIVE_SQL_EXECUTION: REFUSED_REQUIRES_SEPARATE_HUMAN_AUTHORIZATION
FUTURE_SQL_IDENTITY: SA_DISPOSABLE_SYNTHETIC_CONTAINER_ONLY_NOT_PRODUCTION_GUIDANCE
RUNTIME_HARNESS_SELF_CHECK: PASS
PENDING_FIXED_CASES: 9
DOCKER_SQL_SQLCMD_API_EXECUTION: NOT_INVOKED
EXIT_CODE: 0
~~~

Windows PowerShell 5.1 wrapper:

~~~text
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\evals\draft\validation\validate_runtime.ps1
POWERSHELL_EDITION: Desktop
POWERSHELL_VERSION: 5.1.26100.9278
RUNTIME_HARNESS_MODE: R4C_OFFLINE_ONLY
LIVE_SQL_EXECUTION: REFUSED_REQUIRES_SEPARATE_HUMAN_AUTHORIZATION
RUNTIME_HARNESS_SELF_CHECK: PASS
PENDING_FIXED_CASES: 9
DOCKER_SQL_SQLCMD_API_EXECUTION: NOT_INVOKED
PYTHON_RUNTIME_HARNESS_EXIT_CODE: 0
----------------------------------------------------------------------
Ran 107 tests in 64.545s

OK
OFFLINE_RUNTIME_UNIT_TEST_EXIT_CODE: 0
LIVE_SQL_EXECUTION_AFTER_TESTS: NOT_INVOKED
EXIT_CODE: 0
~~~

Original-test retention was calculated by AST-reading the starting commit with
`git show` and comparing all `test_*` function names to both current modules:

~~~text
OLD_TESTS_DISCOVERED: 65
CORE_TESTS_CURRENT: 88
LIVE_TESTS_CURRENT: 19
TOTAL_TESTS_CURRENT: 107
NEW_TESTS_CURRENT: 42
MISSING_OLD_TESTS: 0
OLD_TESTS: 65/65 PASS
MISSING_NAMES: NONE
EXIT_CODE: 0
~~~

Therefore:

~~~text
OLD_TESTS: 65/65 PASS
NEW_TESTS: 42
TOTAL_TESTS: 107/107 PASS
~~~

### Syntax, schema, dependency, and digest checks

The four changed Python files were parsed and compiled in memory with the
repository interpreter:

~~~text
PYTHON_AST_PARSE: PASS 4 FILES
PYTHON_IN_MEMORY_COMPILE: PASS 4 FILES
BYTECODE_FILES_WRITTEN: NO
EXIT_CODE: 0
~~~

Runtime evidence schema:

~~~text
RUNTIME_SCHEMA_DRAFT7_SELF_CHECK: PASS
RUNTIME_SCHEMA_RECORD_VERSION_CONST: 1.1
EXIT_CODE: 0
~~~

Fixed corpus digest:

~~~text
FIXED_CORPUS_NORMALIZED_SHA256: 1f5ac1add98afca7594daf2feb80a0316d5e18d9755a3ca105afbe611e1ed3e1
PINNED_FIXED_CORPUS_NORMALIZED_SHA256: 1f5ac1add98afca7594daf2feb80a0316d5e18d9755a3ca105afbe611e1ed3e1
FIXED_CORPUS_DIGEST_CHECK: PASS
EXIT_CODE: 0
~~~

Dependency evidence:

~~~text
PYTHON_VERSION: 3.13.7
DEPENDENCY_VERSION: attrs==25.4.0
DEPENDENCY_VERSION: jsonschema==4.26.0
DEPENDENCY_VERSION: jsonschema-specifications==2025.9.1
DEPENDENCY_VERSION: referencing==0.37.0
DEPENDENCY_VERSION: rpds-py==0.30.0
EXIT_CODE: 0
~~~

### Metadata and privacy gates

Both metadata entry points passed:

~~~text
.\.venv\Scripts\python.exe -B .\evals\draft\validation\validate_draft.py
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\evals\draft\validation\validate_draft.ps1
VALIDATOR_MODE: METADATA_ONLY_NO_SQL_EXECUTION
PYTHON_VERSION: 3.13.7
SQL_EXECUTION_VALIDATION: PENDING
INDEPENDENT_LABEL_REVIEW: INITIAL_AUDIT_COMPLETE_FINAL_REREVIEW_PENDING
JSON_SCHEMAS: 3 DRAFT7_VALID
JSON_YAML_DOCUMENTS: 25 SCHEMA_VALID
MANIFEST_CASES: 12
TAXONOMY_CELLS: 12 UNIQUE_COMPLETE
CHALLENGING_CASES: 1 case_12
GROUND_TRUTH_LABELS: 12 DRAFT_UNREVIEWED
EXECUTION_REQUIRED_CASES: 7 PENDING
EXECUTION_CONFIRMATION_CASES: 2 PENDING
STATIC_CLASSIFICATION_CASES: 3 NOT_REQUIRED
SQL_LINE_RANGES: 9 IN_BOUNDS
DISPOSITION_ENUMS: PASS WARN BLOCK SANDBOX_ERROR
PRIVACY_CREDENTIAL_PATTERN_SCAN: PASS 53 PAYLOAD_FILES
FROZEN_CORPUS: NOT_CREATED
DIRECT_EXIT_CODE: 0
POWERSHELL_PYTHON_VALIDATOR_EXIT_CODE: 0
POWERSHELL_EXIT_CODE: 0
~~~

The changed-source scan inspected only the eight changed project text files and
printed pattern counts, never matched text or environment values:

~~~text
CHANGED_PROJECT_TEXT_FILES_SCANNED: 8
PRIVATE_KEY_HEADER_MATCHES: 0
OPENAI_STYLE_SECRET_MATCHES: 0
AWS_ACCESS_KEY_MATCHES: 0
BEARER_CREDENTIAL_MATCHES: 0
URI_EMBEDDED_CREDENTIAL_MATCHES: 0
CHANGED_SOURCE_HIGH_CONFIDENCE_CREDENTIAL_SCAN: PASS
EXIT_CODE: 0
~~~

### Corpus and repository boundaries

Each command below returned no diff and exit code `0`:

~~~text
git diff -- evals/draft/cases
git diff -- evals/draft/contracts
git diff -- evals/draft/seeds
git diff -- evals/draft/fixtures/seeds
git diff -- evals/draft/ground_truth
git diff -- evals/frozen
~~~

Direct label-state count:

~~~text
GROUND_TRUTH_FILES: 12
DRAFT_UNREVIEWED_COUNT: 12
EXECUTION_VALIDATION_PENDING_COUNT: 9
EXECUTION_VALIDATION_NOT_REQUIRED_COUNT: 3
GROUND_TRUTH_STATUS_CHECK: PASS
EXIT_CODE: 0
~~~

`Test-Path -LiteralPath evals/frozen` returned `False`. Final diff/status checks
and the exact eight-file staging boundary were repeated immediately before the
commit.

Final pre-commit repository checks:

~~~text
git diff --check
EXIT_CODE: 0
RESULT: no whitespace errors; Git emitted advisory LF-to-CRLF working-copy warnings for four pre-existing tracked paths

git diff --name-only
evals/draft/validation/runtime_evidence.schema.json
evals/draft/validation/tests/test_runtime_harness.py
evals/draft/validation/validate_runtime.ps1
evals/draft/validation/validate_runtime.py

git ls-files --others --exclude-standard
evals/draft/validation/tests/test_runtime_live_orchestration.py
evals/draft/validation/validate_runtime_live.py
reviews/06_CODEX_HARNESS_REMEDIATION.md
trajectories/build/PHASE_R4C_CODEX_HARNESS_REMEDIATION.md

COMBINED_CHANGED_FILE_COUNT: 8
UNEXPECTED_CHANGED_FILES: 0

git diff --cached --check
RESULT_AFTER_HEADER_FIX: no output
EXIT_CODE: 0
~~~

### Non-blocking development/probe failures

- One early optional dependency probe included `import yaml` and exited `1`
  with `ModuleNotFoundError: No module named 'yaml'`. PyYAML is not a repository
  dependency; the pinned dependencies above and both validators passed without
  any installation.
- The first guarded live-test development run had one test-only `NameError`
  caused by a misplaced assertion. It was corrected; its module then passed
  19/19 and the combined suite passed 107/107.
- Two ad hoc schema-reporting probes ran `Draft7Validator.check_schema`
  successfully but then exited `1` while attempting to display nonexistent
  top-level keys (`properties`, then `definitions.common`). The corrected probe
  used `definitions.schema_version`, exited `0`, and is the recorded schema
  result above.
- An ad hoc label-count probe first used the nonexistent `review` key and exited
  `1`. The corrected probe used `execution`, exited `0`, and produced the
  recorded 12/9/3 counts above.
- The first `git diff --cached --check` exposed four trailing Markdown
  hard-break spaces in the newly added review header. Those spaces were removed
  and the staged whitespace check was rerun successfully before commit.

These were local reporting/test-development errors. None invoked Docker,
sqlcmd, SQL Server, LocalDB, submitted SQL, or an external API.

## Remaining live-validation requirements

Even after offline remediation passes, the following remain explicitly
`LIVE_VALIDATION_REQUIRED`:

- end-to-end hexadecimal UTF-16LE snapshot transport through the pinned
  SQL Server/sqlcmd/container/pipe/file path;
- actual database collation and returned ordering;
- actual `-r1` stderr behavior by command class;
- pinned ODBC sqlcmd presence, identity, version, and option support;
- authentication and database lifecycle behavior;
- orchestration stop behavior and outer cleanup against the disposable runtime;
- zero container/volume/network residue after the authorized attempt;
- all nine pending cases' preconditions, two executions, snapshots,
  postconditions, state diffs, idempotency, and case-level classifications.

## Commit and final status

- **Commit subject required:**
  `test(eval): remediate independent runtime harness findings`
- **Remediation commit hash:** intentionally reported by the post-commit
  `git rev-parse HEAD` evidence and final human-facing report; a commit cannot
  truthfully embed its own content-derived hash.
- **Post-commit Git status:** intentionally reported after this file is
  committed so the result is current rather than self-referential.
- **Offline gate result at content finalization:** **PASS**. The phase handoff is
  issued only if the exact-subject commit succeeds and the post-commit working
  tree is clean.
