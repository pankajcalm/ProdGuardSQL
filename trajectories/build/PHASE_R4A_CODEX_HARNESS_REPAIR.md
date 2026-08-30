# ProdGuard SQL — Phase R4A Codex harness repair trajectory

**Recorded:** 2026-08-30 17:47:44 -04:00 (America/New_York)
**Workspace:** `C:\DEV\ProdGuardSQL`
**Agent:** Codex, primary local implementation agent
**Phase:** R4A — durable snapshot-harness repair
**Starting commit:** `821e0f765e19e47bbb894b1634aa77a2143faebf`
**Status:** PASS — offline repair and validation only

This trajectory records observable actions and sanitized outputs. It does not
record private chain-of-thought, credential values, or unrelated machine data.

## 1. Exact instruction received

The complete governing instruction is reproduced verbatim below. Its source
SHA-256 is `bc9598c8d8ec6f1fab5fbe4d619058003771fa0e4a451e411ce866d27c459efd`.

~~~text
Continue ProdGuard SQL in:

C:\DEV\ProdGuardSQL

PHASE R4A — DURABLE SNAPSHOT-HARNESS REPAIR

This phase repairs and tests the fixed-corpus SQL Server validation harness
without running Docker or SQL Server.

The purpose is to ensure that every future SQL command retains:

- its sanitized command description;
- exact query identity;
- stdout;
- stderr;
- exit code;
- start and finish timestamps;
- parse result;
- failure classification;

before any exception is raised.

This phase must not:

- start a Docker container;
- execute T-SQL;
- contact SQL Server or LocalDB;
- call OpenAI or another model API;
- run the baseline;
- implement the ProdGuard parser;
- implement ProdGuard detectors or deterministic product rules;
- implement the analysis agent;
- implement the product sandbox executor;
- implement the product verifier;
- implement the product report generator or UI;
- change any evaluation script, contract, seed, provisional label, taxonomy,
  severity, disposition, or line range;
- create evals/frozen;
- claim SQL Server validation.

The harness created here is fixed-corpus evaluation infrastructure only.
It is not the ProdGuard product executor.

============================================================
A. VERIFY THE STARTING STATE
============================================================

Run:

git status --short --branch
git branch --show-current
git rev-parse HEAD
git show --stat --oneline --decorate HEAD

Expected:

- branch: main
- HEAD:
  821e0f765e19e47bbb894b1634aa77a2143faebf
- clean working tree

If the branch, HEAD, or cleanliness differs:

- do not clean, reset, amend, stash, or overwrite anything;
- report HARNESS_REPAIR_BLOCKED;
- stop for human direction.

Read completely:

- PRODGUARD_SPEC_V2_FINAL.md
- IMPLEMENTATION_HANDOFF.md
- docs/AMENDMENT_003_PREFLIGHT_DECOUPLING.md
- reviews/03_SQL_EXECUTION_VALIDATION.md
- trajectories/build/PHASE_R3_CODEX_SQL_VALIDATION.md
- reviews/01_DRAFT_LABEL_AUDIT.md
- reviews/02_CODEX_REMEDIATION_DISPOSITIONS.md
- all files under evals/draft/validation/
- the draft manifest and schemas

Confirm:

- all 12 labels remain DRAFT_UNREVIEWED;
- nine cases remain execution_validation: PENDING;
- evals/frozen does not exist;
- no ProdGuard product implementation exists;
- the failed transient R3 runtime harness was not committed.

============================================================
B. RECORD THE R3 ROOT-CAUSE BOUNDARY
============================================================

Create:

reviews/04_SNAPSHOT_HARNESS_REPAIR.md

Record:

1. SQL Server startup and sa authentication passed in R3.
2. Case 01 database creation, schema installation, seed installation, and
   preconditions passed.
3. The pre-state snapshot command returned nonzero.
4. The exact stdout, stderr, argv, and client error were not retained.
5. No submitted case script ran.
6. Therefore the snapshot root cause remains UNKNOWN.
7. No document may claim that FOR JSON, sqlcmd formatting, Docker, SQL Server,
   authentication, encoding, query syntax, or output parsing was the root cause
   until a retained command record proves it.
8. The R4A repair addresses evidence retention and snapshot protocol robustness,
   not an assumed root cause.

============================================================
C. RECREATE A DURABLE FIXED-CORPUS HARNESS
============================================================

Create durable validation tooling under:

evals/draft/validation/

Suggested files:

- validate_runtime.py
- validate_runtime.ps1
- runtime_evidence.schema.json

The existing metadata-only validator must remain separate and continue to pass.

The runtime harness must:

- accept no command-line arguments;
- accept no arbitrary connection string;
- accept no arbitrary SQL script path;
- load only the fixed draft manifest;
- reject paths outside evals/draft;
- select only the nine PENDING cases;
- contain no defect detection;
- contain no LLM logic;
- contain no baseline logic;
- calculate no ProdGuard score;
- use only the future exact disposable container name supplied internally;
- never connect to native SQL Server or LocalDB.

For corpus execution design, use only the already proven SA_FALLBACK identity.

Do not include the failed automatic prodguard_runner startup path in this
corpus-validation harness.

Document clearly:

- this is acceptable only for a disposable isolated synthetic validation
  container;
- it is not a recommendation to use sa in production;
- the future ProdGuard product may implement an explicitly created
  least-privileged database identity separately.

============================================================
D. COMMAND CAPTURE MUST BE WRITE-FIRST
============================================================

Implement one command-execution abstraction for every future docker, docker cp,
docker exec, and sqlcmd operation.

Before launching a process, create a unique command directory and atomically
write:

command.json

It must contain:

- command_id;
- logical operation;
- case ID, when applicable;
- query purpose;
- exact query text or committed query-file path;
- query SHA-256;
- sanitized argv;
- executable identity;
- environment-variable NAMES supplied;
- working directory;
- start timestamp;
- expected output type;
- timeout;
- credential_redaction_applied: true.

It must never contain:

- password values;
- OPENAI_API_KEY;
- authorization headers;
- reversible credential derivatives;
- unrelated machine identifiers.

Open these files before process launch:

- stdout.txt
- stderr.txt

Use a streaming process design, such as subprocess.Popen with file handles,
rather than holding all output only in memory.

After the process exits, atomically write:

result.json

It must contain:

- command_id;
- exit code;
- finish timestamp;
- elapsed milliseconds;
- timed_out;
- stdout file path;
- stderr file path;
- stdout byte count;
- stderr byte count;
- parser status;
- sanitized failure classification.

Only after command.json, stdout.txt, stderr.txt, and result.json are safely
closed may the harness interpret the result or raise an exception.

A nonzero command must never cause its raw output or command record to be lost.

If process launch itself fails:

- retain command.json;
- retain the Python exception type and sanitized message in result.json;
- create empty stdout.txt and stderr.txt if necessary;
- then raise.

Use temporary-file-plus-atomic-rename semantics for JSON records so interrupted
writes do not produce apparently valid partial evidence.

============================================================
E. RECORD SQLCMD IDENTITY
============================================================

The future live harness must record, before case execution:

- exact sqlcmd executable path;
- whether it is the ODBC or Go variant;
- complete version output;
- supported options relevant to this harness.

The expected executable is currently:

/opt/mssql-tools18/bin/sqlcmd

Do not assume variant behavior merely from the filename.

The future probe must retain output from:

sqlcmd -?

or the appropriate harmless version/help command.

This probe is part of environment evidence and is not a submitted SQL run.

============================================================
F. ROBUST SNAPSHOT PROTOCOL
============================================================

Use committed or deterministically generated snapshot query files rather than
embedding a large query directly in shell quoting.

For each affected table, generate a query with this logical shape:

SET NOCOUNT ON;

DECLARE @snapshot nvarchar(max) =
(
    SELECT <explicit ordered columns>
    FROM <exact approved table>
    ORDER BY <stable key columns>
    FOR JSON PATH, INCLUDE_NULL_VALUES
);

SELECT
    N'__PRODGUARD_JSON_BEGIN__'
    + COALESCE(@snapshot, N'[]')
    + N'__PRODGUARD_JSON_END__';

Requirements:

- Every column is explicitly named.
- Every table is from the fixed synthetic schema.
- Every row order uses stable key columns.
- No SELECT * is permitted.
- No arbitrary table name is accepted.
- The query file and hash are retained in the command record.
- SET NOCOUNT ON suppresses row-count prose.
- Sentinel values distinguish JSON from sqlcmd formatting output.
- The parser joins output between the begin and end sentinels before JSON
  decoding.
- Anything before or after the sentinels is retained as raw output.
- Missing sentinel, duplicate sentinel, invalid JSON, truncated JSON, blank
  output, or unexpected additional result sets fail closed with a specific
  classification.

Use a minimal documented sqlcmd option set for the future execution:

- tcp:127.0.0.1,1433
- explicit database
- -U sa
- password through SQLCMDPASSWORD inside the container
- -C
- -b
- -r1
- bounded login and query timeouts
- -h -1
- -w 65535
- -y 0
- input from a fixed query file

Do not combine -W with -y or -Y.

Do not put a password in -P.

The exact final option set must be recorded by the harness and reviewed before
live execution.

============================================================
G. SEPARATE SNAPSHOT CONTENT FROM SNAPSHOT METADATA
============================================================

The future pre_state.json and post_state.json must contain:

- case ID;
- table name;
- ordered columns;
- stable key columns;
- row count;
- parsed JSON rows;
- canonical JSON SHA-256;
- query SHA-256;
- command ID;
- SQL Server version;
- capture timestamp.

Canonicalization rules:

- UTF-8;
- JSON arrays preserve database key order;
- object keys serialized in a deterministic order;
- separators contain no discretionary whitespace;
- null remains JSON null;
- numeric and boolean values remain typed;
- no timestamp is included inside the hashed state payload unless it is an
  actual table column.

The raw stdout and stderr remain separate evidence and are not replaced by the
parsed snapshot.

============================================================
H. OFFLINE UNIT TESTS — NO DOCKER
============================================================

Create tests using a fake executable or mocked process adapter.

The tests must prove:

1. Successful command:
   - command.json exists before execution begins;
   - stdout and stderr files exist;
   - exit code 0 is retained;
   - result.json is written;
   - valid sentinel JSON is parsed.

2. Nonzero command:
   - stdout is retained;
   - stderr is retained;
   - exit code is retained;
   - command.json and result.json exist;
   - the exception is raised only after evidence is persisted.

3. Process-launch exception:
   - command.json remains;
   - result.json records the sanitized exception;
   - empty output files remain;
   - no secret appears.

4. Timeout:
   - partial stdout and stderr remain available;
   - timed_out is true;
   - exit/termination result is recorded.

5. Wrapped JSON:
   - JSON split across multiple output lines is reconstructed between sentinels.

6. Missing sentinel:
   - fails closed with SNAPSHOT_SENTINEL_MISSING.

7. Duplicate sentinel:
   - fails closed with SNAPSHOT_SENTINEL_AMBIGUOUS.

8. Invalid JSON:
   - fails closed with SNAPSHOT_JSON_INVALID.

9. Blank output:
   - fails closed with SNAPSHOT_OUTPUT_EMPTY.

10. Credential redaction:
    - supplied fake secret values do not appear in command.json, result.json,
      stdout.txt, stderr.txt, test reports, or trajectory.

11. Atomic-write interruption:
    - a partial temporary JSON file is never mistaken for a complete command or
      result record.

12. Deterministic canonicalization:
    - the same row state produces the same SHA-256;
    - changed row state produces a different SHA-256.

Use repository-pinned dependencies only.
Prefer the Python standard library where practical.

Do not run Docker, sqlcmd, SQL Server, LocalDB, or an API in these tests.

============================================================
I. WINDOWS ENTRY POINT
============================================================

The PowerShell wrapper must be compatible with Windows PowerShell 5.1.

It must:

- use the repository .venv Python;
- accept no arguments;
- invoke the fixed runtime harness;
- clearly report that live execution requires a separately authorized phase;
- refuse to run live SQL in R4A;
- offer a test-only mode internally fixed for this phase.

R4A must run only the offline unit tests and metadata validation.

============================================================
J. VALIDATION
============================================================

Run:

1. Existing Windows PowerShell metadata validator.
2. Existing direct Python metadata validator.
3. New offline snapshot-harness unit tests.
4. Python syntax/AST compilation checks.
5. Runtime-evidence JSON Schema self-validation.
6. Privacy and credential-pattern scan.
7. Git diff inspection.

Confirm:

- no Docker process was invoked;
- no sqlcmd process was invoked;
- no SQL was executed;
- no API was called;
- no case script, contract, seed, or label changed;
- all 12 labels remain DRAFT_UNREVIEWED;
- all nine runtime cases remain PENDING;
- evals/frozen does not exist;
- no ProdGuard product component exists.

============================================================
K. REVIEW HANDOFF
============================================================

Update:

reviews/04_SNAPSHOT_HARNESS_REPAIR.md

Include:

- files created;
- architecture of command capture;
- snapshot query protocol;
- complete test matrix;
- exact test results;
- unresolved risks;
- exact proposed future sqlcmd option set;
- why another container has not yet been authorized.

Create:

trajectories/build/PHASE_R4A_CODEX_HARNESS_REPAIR.md

Record:

- exact instruction;
- starting commit;
- files inspected;
- files created or modified;
- commands and outputs;
- test failures and corrections;
- security decisions;
- confirmation that no live SQL or Docker execution occurred;
- final status.

Do not modify:

- reviews/03_SQL_EXECUTION_VALIDATION.md;
- trajectories/build/PHASE_R3_CODEX_SQL_VALIDATION.md;
- any draft script;
- any contract;
- any seed;
- any ground-truth label.

============================================================
L. COMMIT AND STOP
============================================================

Before committing, run:

git diff --name-only
git diff -- evals/draft/cases
git diff -- evals/draft/contracts
git diff -- evals/draft/seeds
git diff -- evals/draft/ground_truth
git diff -- evals/frozen
git status --short

The case, contract, seed, and ground-truth diffs must all be empty.
evals/frozen must not exist.

Commit with:

test(eval): harden SQL snapshot harness evidence capture

Required final report:

- PASS or BLOCKED;
- branch and Git status;
- repair commit hash;
- files created or modified;
- offline test count and result;
- metadata-validator results;
- command-capture persistence result;
- sentinel JSON parser result;
- timeout and nonzero-exit capture result;
- credential-redaction result;
- exact proposed future sqlcmd option set;
- confirmation no Docker or SQL ran;
- confirmation no API ran;
- confirmation no evaluation case, contract, seed, or label changed;
- confirmation all labels remain DRAFT_UNREVIEWED;
- confirmation all nine SQL cases remain PENDING;
- confirmation evals/frozen does not exist;
- confirmation no ProdGuard detector or product component exists.

End exactly with:

READY FOR CLAUDE CODE HARNESS REVIEW

or

HARNESS REPAIR BLOCKED

Stop after the commit and report.
~~~

## 2. Mandatory starting-state gate

Commands:

~~~powershell
git status --short --branch
git branch --show-current
git rev-parse HEAD
git show --stat --oneline --decorate HEAD
~~~

Observed output:

~~~text
## main
main
821e0f765e19e47bbb894b1634aa77a2143faebf
821e0f7 (HEAD -> main) test(eval): record blocked SQL Server corpus validation
 reviews/03_SQL_EXECUTION_VALIDATION.md             |  136 +++
 .../build/PHASE_R3_CODEX_SQL_VALIDATION.md         | 1108 ++++++++++++++++++++
 2 files changed, 1244 insertions(+)
~~~

The branch, HEAD, and clean-worktree requirements all passed before any R4A
file was created.

## 3. Files inspected completely

- `PRODGUARD_SPEC_V2_FINAL.md`
- `IMPLEMENTATION_HANDOFF.md`
- `docs/AMENDMENT_003_PREFLIGHT_DECOUPLING.md`
- `reviews/03_SQL_EXECUTION_VALIDATION.md`
- `trajectories/build/PHASE_R3_CODEX_SQL_VALIDATION.md`
- `reviews/01_DRAFT_LABEL_AUDIT.md`
- `reviews/02_CODEX_REMEDIATION_DISPOSITIONS.md`
- `evals/draft/validation/validate_draft.py`
- `evals/draft/validation/validate_draft.ps1`
- `evals/draft/validation/requirements.lock`
- `evals/draft/manifest.yaml`
- `evals/draft/schemas/manifest.schema.json`
- `evals/draft/schemas/deployment-contract.schema.json`
- `evals/draft/schemas/ground-truth.schema.json`
- `evals/draft/fixtures/schema.sql`

The initial inspection confirmed twelve `DRAFT_UNREVIEWED` labels, nine
`PENDING` runtime cases, no `evals/frozen`, no committed R3 runtime harness or
runtime schema, and no ProdGuard product implementation.

## 4. Files created or modified

Only these six R4A files were created:

- `evals/draft/validation/validate_runtime.py`
- `evals/draft/validation/validate_runtime.ps1`
- `evals/draft/validation/runtime_evidence.schema.json`
- `evals/draft/validation/tests/test_runtime_harness.py`
- `reviews/04_SNAPSHOT_HARNESS_REPAIR.md`
- `trajectories/build/PHASE_R4A_CODEX_HARNESS_REPAIR.md`

No pre-existing case, contract, seed, label, schema, manifest, taxonomy,
review, or R3 trajectory was modified. No dependency was added; the runtime
harness uses the standard library plus the repository-pinned `jsonschema`
dependency already declared in `evals/draft/validation/requirements.lock`.

## 5. Implementation actions and security decisions

### Fixed corpus

- Pinned the exact nine `PENDING` case identities and their case, contract,
  seed, ground-truth, shared-schema, and target-table mappings.
- Bound the complete 12-case draft input corpus to normalized SHA-256
  `1f5ac1add98afca7594daf2feb80a0316d5e18d9755a3ca105afbe611e1ed3e1`.
- Rejected absolute, traversing, missing, linked, junction, or reparse-point
  paths and any case/path/table/content drift.

### Durable evidence

- Added strict Draft 7 record types for command, result, snapshot state, and
  sqlcmd identity evidence, plus cross-field semantic validation.
- Added unique command directories; atomic `command.json` before launch;
  pre-opened streaming stdout/stderr; flush, `fsync`, close, and atomic
  `result.json`; parsing and exceptions occur only after persistence.
- Added complete-record loading that binds `commands/<command_id>`, companion
  command/stdout/stderr records, byte counts, final parser state, and safe path
  components.
- Kept timeout/wait/termination facts independent from final capture/write
  classification. Stream incompleteness is explicit, output-finalization
  failure cannot corrupt termination state, and original launch/wait exception
  type/message survives compound failures.
- Added nonempty sanitized fallbacks for empty Python exception messages.
- Bound live-result observation truth to evidence mode and actual launch state.

### Credential boundary

- Records contain child environment-variable names only.
- Exact fake secret values are redacted across stream chunk boundaries, argv,
  exception text, parser-detail keys and values, and all retained artifacts.
- Secret-like child environment names automatically register their values for
  redaction. Provider-key names and authorization headers are prohibited.
- The inert future Docker environment is a fixed host allowlist. It strips
  provider keys and Docker host/context overrides. Password arguments are
  prohibited; the fixed design uses container environment transport only.

### Snapshot protocol and future command identity

- Generated explicit-column, stable-key-ordered, `NOCOUNT`, sentinel-wrapped
  `FOR JSON PATH, INCLUDE_NULL_VALUES` queries for the ten fixed tables.
- Added strict UTF-8/BOM/multiline parsing and fail-closed classifications for
  missing, duplicate, reversed, truncated, malformed, wrongly shaped, wrongly
  typed, duplicate-key, unordered, noisy, or stderr-bearing captures.
- Separated canonical row-state hashes from metadata/timestamps and bound each
  snapshot record to case, table, query SHA-256, command, and source stream.
- Added an offline sqlcmd help-output classifier. The future readiness gate
  requires retained ODBC identity and exact `-r[0|1]` evidence; it does not
  infer behavior from the executable path.
- Restricted Docker `CommandSpec` values to internally fixed factory shapes.
  The fixed snapshot spec binds case, table, query text/hash, context,
  container, and container `-i` query path; altered context/container/path or
  arbitrary Docker argv is rejected.
- Kept all Docker/sqlcmd factories inert. The R4A runner refuses them.

## 6. Test failures encountered and corrections

Development was fail-closed and iterative. The following failures were
observed and corrected before the final run:

1. The first 36-test draft had three boundary-test failures involving
   case/path identity, contract target tables, and linked ancestors. The fixed
   corpus loader and fixtures were reconciled; 36 tests then passed.
2. After factory and evidence checks expanded the suite, a timestamp-format
   test exposed that JSON Schema format validation alone was insufficient.
   Explicit real-UTC timestamp semantics were added.
3. Failure-matrix review found compound timeout plus output-finalization and
   wait/reap plus output-finalization states that could fail schema validation
   before `result.json`. Lifecycle state and final classification were
   separated, and regressions were added.
4. A compound launch plus `fsync` failure overwrote the required original
   launch exception. Original sanitized exception evidence is now preserved.
5. Timeout/wait failures could mask simultaneous stream-read failures. Output
   capture incompleteness now takes classification priority while lifecycle
   facts remain recorded.
6. Empty Python exception messages violated the schema's nonempty-message
   invariant. Generic sanitized fallbacks and launch/wait regressions were
   added.
7. Complete records were initially loadable without binding their directory,
   companions, or byte counts. Link-aware ID/companion/size checks were added.
8. The fixed ODBC argv originally accepted Go identity and generic `-r`
   evidence. Readiness now requires ODBC plus the explicit 0/1 option domain.
9. A future snapshot Docker spec was not originally bound to the exact context,
   container, and `-i` path. Fixed factory matching and negative drift tests
   now enforce the relationship.
10. A live result could initially deny an observation after a successful live
    process launch. Schema and semantic checks now bind the flag to mode and
    launch state while still allowing a failed live launch to record `false`.
11. An initial local credential-pattern regex was overbroad and reported four
    source-code false positives for sanitization-related string assignments.
    No credential value was found or printed. The final scan uses
    high-confidence credential formats plus private-profile and authorization
    patterns.
12. A Python bytecode cache appeared during an audit compile. It is ignored by
    both `__pycache__/` and `*.pyc` repository rules and is excluded by exact
    file staging; it is not project evidence or a commit artifact.
13. The first fixed-spec revision omitted a `docker cp` `CommandSpec` and used
    an empty snapshot environment-name set, which could not match the safe
    Docker child environment. Fixed specs now cover all five future operations,
    bind staged query bytes and destination, require canonical allowlisted
    environment names plus fixed timeouts/workdir, and traverse the offline
    runner boundary without launching Docker.
14. Complete command and result records initially validated independently, so
    a forged live result could accompany an offline fake command. The loader
    now requires matching evidence modes and requires every live result,
    including a failed launch, to be backed by an authorized Docker command.

## 7. Validation commands and outputs

### Windows PowerShell 5.1 runtime entry point

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass `
  -File .\evals\draft\validation\validate_runtime.ps1
~~~

Final material output:

~~~text
POWERSHELL_EDITION: Desktop
POWERSHELL_VERSION: 5.1.26100.9278
RUNTIME_HARNESS_MODE: R4A_OFFLINE_ONLY
LIVE_SQL_EXECUTION: REFUSED_REQUIRES_SEPARATE_HUMAN_AUTHORIZATION
RUNTIME_HARNESS_SELF_CHECK: PASS
PENDING_FIXED_CASES: 9
DOCKER_SQL_SQLCMD_API_EXECUTION: NOT_INVOKED
PYTHON_RUNTIME_HARNESS_EXIT_CODE: 0
Ran 65 tests
OK
OFFLINE_RUNTIME_UNIT_TEST_EXIT_CODE: 0
LIVE_SQL_EXECUTION_AFTER_TESTS: NOT_INVOKED
WINDOWS_RUNTIME_WRAPPER_PROCESS_EXIT_CODE: 0
~~~

All 65 test methods passed. The complete matrix is recorded in
`reviews/04_SNAPSHOT_HARNESS_REPAIR.md`.

### Windows PowerShell 5.1 metadata validator

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass `
  -File .\evals\draft\validation\validate_draft.ps1
~~~

Material output and exit status:

~~~text
POWERSHELL_EDITION: Desktop
POWERSHELL_VERSION: 5.1.26100.9278
VALIDATOR_MODE: METADATA_ONLY_NO_SQL_EXECUTION
PYTHON_VERSION: 3.13.7
SQL_EXECUTION_VALIDATION: PENDING
INDEPENDENT_LABEL_REVIEW: INITIAL_AUDIT_COMPLETE_FINAL_REREVIEW_PENDING
DRAFT_CORPUS_STRUCTURE: PASS
JSON_SCHEMAS: 3 DRAFT7_VALID
JSON_YAML_DOCUMENTS: 25 SCHEMA_VALID
MANIFEST_CASES: 12
TAXONOMY_CELLS: 12 UNIQUE_COMPLETE
CHALLENGING_CASES: 1 case_12
GROUND_TRUTH_LABELS: 12 DRAFT_UNREVIEWED
EXECUTION_REQUIRED_CASES: 7 PENDING
EXECUTION_CONFIRMATION_CASES: 2 PENDING
PRIVACY_CREDENTIAL_PATTERN_SCAN: PASS 53 PAYLOAD_FILES
FROZEN_CORPUS: NOT_CREATED
PYTHON_VALIDATOR_EXIT_CODE: 0
WINDOWS_METADATA_WRAPPER_PROCESS_EXIT_CODE: 0
~~~

### Direct Python metadata validator

~~~powershell
.\.venv\Scripts\python.exe -B `
  .\evals\draft\validation\validate_draft.py
~~~

The direct validator returned the same metadata summary and
`DIRECT_METADATA_VALIDATOR_EXIT_CODE: 0`.

### AST and runtime-schema checks

The repository Python parsed these exact files with `ast.parse`:

- `evals/draft/validation/validate_runtime.py`
- `evals/draft/validation/tests/test_runtime_harness.py`

`Draft7Validator.check_schema` validated
`evals/draft/validation/runtime_evidence.schema.json`.

~~~text
PYTHON_AST_FILES: 2 PASS
RUNTIME_EVIDENCE_SCHEMA: DRAFT7_VALID
AST_SCHEMA_VALIDATION_EXIT_CODE: 0
AST_SCHEMA_PROCESS_EXIT_CODE: 0
~~~

### Privacy and credential-pattern scan

The final scan covers the six R4A files only, does not inspect environment
values, and reports counts/status rather than matching text.

~~~text
R4A_PRIVACY_CREDENTIAL_SCAN: PASS
FILES_SCANNED: 6
SECRET_VALUES_ACCESSED: NO
PRIVACY_CREDENTIAL_SCAN_EXIT_CODE: 0
~~~

## 8. Human checkpoints and phase boundary

- No additional container was authorized. None was started, stopped, removed,
  inspected, or contacted.
- The future SQL identity remains `sa` only for an isolated disposable
  synthetic container. This is not production identity guidance.
- Live SQL execution requires a separate human authorization after review.
- No Docker, docker CLI, sqlcmd, SQL Server, LocalDB, submitted T-SQL, OpenAI or
  other model API, baseline, or ProdGuard product component ran.
- No evaluation corpus content changed, no result claim was made, all 12 labels
  remain `DRAFT_UNREVIEWED`, all nine runtime cases remain `PENDING`, and
  `evals/frozen` does not exist.

## 9. Final scope and audit checks

The mandatory pre-commit commands were run exactly. `git diff --name-only` and
each protected-path diff were empty because all R4A files were still untracked;
`git status --short` listed only the six intended paths:

~~~text
?? evals/draft/validation/runtime_evidence.schema.json
?? evals/draft/validation/tests/
?? evals/draft/validation/validate_runtime.ps1
?? evals/draft/validation/validate_runtime.py
?? reviews/04_SNAPSHOT_HARNESS_REPAIR.md
?? trajectories/build/PHASE_R4A_CODEX_HARNESS_REPAIR.md
EVALS_FROZEN_EXISTS: False
~~~

The ignored test `__pycache__` is excluded by `.gitignore`; exact file staging
is used. Final read-only durability/security and metadata/evidence audits both
returned GO on the same quiescent implementation hashes:

~~~text
validate_runtime.py: 66B683B30DF9EC144444F45F81E062F071F114FCA16CE3CDC2832A52042698A8
runtime_evidence.schema.json: 1D410DFC657C677152FEAD2CE9F357D260EF601B217B42B5611CC69497D4E279
test_runtime_harness.py: CEA2C829C265E6BE85038FC66A29A0F902CBA7F9845FACA2455DA4EC5E8B609D
validate_runtime.ps1: 353D423E5D9C6FF64EA1F67E182B9D85AFE2A1BCE1C35AE33B29FEE112B0248F
~~~

The audits were internal Codex read-only checks, not the required later Claude
Code harness review and not qualified-human approval.

## 10. Final result

**PASS.** The offline durable snapshot harness, schema, Windows wrapper, and 65
unit tests are ready for the required Claude Code harness review. Live SQL
behavior and the R3 root cause remain unverified and are explicitly deferred.
