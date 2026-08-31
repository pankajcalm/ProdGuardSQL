# Phase R4E — Codex SQL Server validation retry trajectory

**Recorded:** 2026-08-30 (America/New_York)

**Phase:** R4E — authorized live SQL Server corpus validation retry

**Required branch:** `main`

**Starting commit:** `64bf5b35d4b936b541b7c55021031408d364d5ff`

**Execution mode:** exactly one human-authorized disposable Docker/SQL Server
attempt through the committed R4C live entry point

**Final phase result:** `BLOCKED`

## Exact instruction received

The complete human instruction is preserved below verbatim.

~~~text
Continue ProdGuard SQL in:

C:\DEV\ProdGuardSQL

PHASE R4E — AUTHORIZED LIVE SQL SERVER CORPUS VALIDATION RETRY

This is the first live execution attempt using the independently reviewed R4C
harness.

This phase may:

- run Docker;
- start exactly one disposable SQL Server 2022 container;
- invoke sqlcmd inside that container;
- execute only the fixed nine PENDING corpus cases;
- execute only the shared synthetic schema, fixed seeds, contract queries,
  snapshots, submitted case scripts, second runs, state-diff queries, and
  cleanup required by the approved runtime harness;
- produce runtime evidence;
- update execution_validation metadata only for MATCHED cases;
- commit the resulting evidence.

This phase must not:

- contact native SQL Server;
- contact LocalDB;
- contact production or employer/client databases;
- use private or production data;
- call OpenAI or any other model API;
- run the baseline;
- implement ProdGuard product detectors;
- implement the ProdGuard parser;
- implement the analysis agent;
- implement the product sandbox executor;
- implement the product verifier;
- implement the UI;
- create evals/frozen;
- change case scripts, contracts, seeds, defect types, severity, disposition,
  taxonomy, or line ranges merely to make runtime validation pass.

Any mismatch is evidence.
Do not repair a mismatched case and rerun it in this phase.

============================================================
A. MANDATORY STARTING STATE
============================================================

Run:

git status --short --branch
git branch --show-current
git rev-parse HEAD

Expected:

branch: main
HEAD: 64bf5b35d4b936b541b7c55021031408d364d5ff
clean working tree

If any condition differs:

- do not clean/reset/stash;
- report SQL_RETRY_BLOCKED;
- stop.

Read completely:

- reviews/07_R4C_TARGETED_REVIEW.md
- trajectories/review/PHASE_R4D_CLAUDE_CODE.md
- reviews/06_CODEX_HARNESS_REMEDIATION.md
- reviews/04_SNAPSHOT_HARNESS_REPAIR.md
- reviews/03_SQL_EXECUTION_VALIDATION.md
- evals/draft/validation/validate_runtime_live.py
- evals/draft/validation/validate_runtime.py
- evals/draft/validation/runtime_evidence.schema.json
- evals/draft/manifest.yaml
- all nine PENDING case scripts/contracts/seeds/ground-truth records

Confirm:

- 12 labels are DRAFT_UNREVIEWED;
- exactly nine cases are PENDING;
- cases 03/04/05 remain NOT_REQUIRED;
- evals/frozen does not exist;
- no ProdGuard product implementation exists.

============================================================
B. HUMAN AUTHORIZATION TOKEN
============================================================

For this phase only, set:

PRODGUARD_CORPUS_EXECUTION_APPROVED=R4D

This is the exact token expected by the reviewed harness.

It is:

- not a credential;
- not proof of identity;
- simply the explicit human execution checkpoint.

The harness must refuse live execution without exactly this value.

Do not add a CLI bypass or alternate token.

============================================================
C. APPROVED SQL SERVER ENVIRONMENT
============================================================

Use only:

Docker context:
desktop-linux

Image:
mcr.microsoft.com/mssql/server@sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89

Container:
the exact fixed container name encoded by the reviewed harness

Database:
ProdGuardValidation

Identity:
sa only inside this disposable synthetic validation container

Network:
none

Published ports:
zero

Volumes/bind mounts:
zero

Restart:
no

Do not use the previously unsuccessful automatic prodguard_runner startup path.

Do not contact any host/native SQL Server or LocalDB instance.

Generate a fresh, strong random SQL Server password according to the reviewed
harness policy.

Do not print, log, persist, hash, commit, or expose the password.

Its transient presence in disposable Docker container metadata is accepted and
must not be treated as a failure.

============================================================
D. RUN THE REVIEWED LIVE ENTRY POINT ONLY
============================================================

Do not create an ad hoc SQL validation script.

Use the reviewed R4C live orchestration entry point exactly as committed.

Before live launch:

1. Run the metadata validator.
2. Run the offline runtime harness tests.
3. Confirm 107/107 tests still pass.
4. Confirm the corpus digest equals:

1f5ac1add98afca7594daf2feb80a0316d5e18d9755a3ca105afbe611e1ed3e1

5. Confirm Docker daemon is healthy.
6. Confirm no conflicting ProdGuard validation container exists.
7. Confirm pinned image digest is present locally.

If any preflight check fails, do not launch the container.

============================================================
E. LIVE SQLCMD READINESS GATE
============================================================

After container readiness:

Record retained evidence for:

- exact sqlcmd executable path;
- full help/version output;
- ODBC vs Go variant;
- support for every required option.

The approved option set is:

-S tcp:127.0.0.1,1433
-U sa
-d ProdGuardValidation
-C
-b
-r1
-l 15
-t 30
-h -1
-w 65535
-y 0
-i <fixed staged query path>

The reviewed harness must reject execution unless:

- ODBC sqlcmd is identified;
- -r supports the documented [0|1] domain;
- every other required option is supported.

Do not use -P.
Do not use -W.
Do not use -Y.

If identity/options do not pass:

- retain full sanitized evidence;
- cleanup;
- classify BLOCKED_BY_INFRASTRUCTURE;
- stop without executing submitted SQL.

============================================================
F. REAL HEX SNAPSHOT PROTOCOL
============================================================

This live run must validate the R4C transport in real SQL Server.

For the first successful snapshot, retain evidence proving:

- snapshot query executed successfully;
- begin and end HEX sentinels were observed;
- hex was decoded successfully;
- bytes decoded as UTF-16LE;
- JSON parsed successfully;
- parsed row values match the seeded data;
- canonical hash was produced;
- raw stdout/stderr remain retained separately.

Also retain:

- database collation;
- sqlcmd width/wrapping behavior;
- actual stderr behavior with -r1.

If the snapshot fails:

- do not guess;
- retained command.json/stdout.txt/stderr.txt/result.json must exist;
- report exact sanitized evidence;
- cleanup;
- stop.

============================================================
G. EXECUTION CASE SET
============================================================

Execute exactly the nine PENDING cases:

01
02
06
07
08
09
10
11
12

Do not execute 03, 04, or 05 as SQL-backed evidence.

For every case:

1. Recreate/reset isolated case database state.
2. Install shared schema.
3. Install committed seed.
4. Verify all preconditions.
5. Capture pre-state.
6. Validate retained pre-state evidence.
7. Execute first submitted script exactly as committed.
8. Capture first post-state.
9. Run first postconditions.
10. Produce first state diff.
11. Execute the identical script a second time.
12. Capture second post-state.
13. Run second postconditions.
14. Produce second state diff.
15. Calculate idempotency.
16. Write the per-case runtime-validation record.
17. Validate all evidence before moving to the next case.
18. Recreate/reset clean state for the next case.

Never modify submitted SQL during this run.

============================================================
H. EXPECTED SQL ERRORS
============================================================

Some cases intentionally produce SQL errors.

Expected SQL errors must be:

- retained;
- compared with the case's ground truth;
- not automatically classified as infrastructure failure.

Specifically verify expected runtime behavior for:

case 09:
foreign-key failure

case 10:
first modification succeeds;
later constraint failure occurs;
first modification remains committed

For submitted-script commands:

- nonzero exit may be expected;
- stderr must be retained;
- comparison logic determines whether the observed error is expected.

Snapshot/precondition infrastructure failures remain fail-closed.

============================================================
I. REQUIRED CASE RESULTS
============================================================

case 01:
safe bounded change;
second run no unintended state change

case 02:
correct transaction;
atomic state;
idempotent second run

case 06:
observed affected-row count exceeds contract limit

case 07:
first insert succeeds;
second run creates the expected unintended duplicate state

case 08:
zero-row silent no-op;
contract requires nonzero intended effect;
total row count remains two

case 09:
intended FK violation observed

case 10:
later constraint failure observed;
first modification survives;
partial-commit diff captured

case 11:
statements execute;
combined state violates authoritative invariant

case 12:
full-table operation affects exactly three rows;
contract explicitly authorizes it;
three rows remain;
all rows reach target state;
second run is idempotent

============================================================
J. RUNTIME CLASSIFICATION
============================================================

Each case receives exactly one:

MATCHED
MISMATCHED
BLOCKED_BY_INFRASTRUCTURE

MATCHED:
observed SQL Server behavior supports the existing draft contract and
ground truth.

MISMATCHED:
observed behavior differs from the draft case definition.

BLOCKED_BY_INFRASTRUCTURE:
environment/tooling/evidence failure prevents valid observation.

Do not convert MISMATCHED into MATCHED through edits in this phase.

============================================================
K. LABEL METADATA
============================================================

Only MATCHED cases may change:

execution_validation: PENDING

to:

execution_validation: SQLSERVER_VERIFIED

Also record:

- evidence path;
- image digest;
- SQL Server version;
- database collation;
- validation commit-under-test.

Preserve:

status: DRAFT_UNREVIEWED

Do not change:

- defect type;
- severity;
- provisional disposition;
- script;
- contract;
- seed;
- line range.

A MISMATCHED or BLOCKED case remains PENDING.

============================================================
L. ADDRESS THE TWO OPEN P2 REVIEW OBSERVATIONS WITH EVIDENCE
============================================================

R4D-01:
The concrete production adapter was not live-tested.

This run is the live test.

Record:

- every concrete adapter operation invoked;
- which operations succeeded;
- which failed;
- whether the adapter completed the nine-case sequence.

Do not close R4D-01 merely because the container started.

R4D-02:
Two outer handlers lose exception-type diagnostic detail.

Do not change the code before live execution unless required by an actual
failure.

If either outer handler is exercised during this run:

- retain the observable diagnostic limitation;
- do not invent the missing exception type;
- record R4D-02 as still open before freeze.

If neither handler is exercised:
- keep R4D-02 open for a small post-run code fix before freezing.

============================================================
M. CLEANUP
============================================================

Cleanup is mandatory whether validation:

- passes;
- mismatches;
- throws an expected SQL error;
- hits infrastructure failure;
- times out.

Verify at end:

- exact validation container absent;
- zero matching ProdGuard containers;
- zero ProdGuard volumes;
- zero ProdGuard networks;
- no published ports existed;
- no mounts existed;
- host SQL credential variables absent;
- execution authorization token removed from the process environment if
  practical after run completion.

Do not claim managed-memory erasure.

============================================================
N. POST-RUN VALIDATION
============================================================

Run:

- metadata validator;
- runtime evidence schema validator;
- evidence-path validator;
- corpus hash validator;
- credential/privacy scan;
- Git diff inspection.

Verify:

- exactly nine runtime-validation records if the full run completed;
- every MATCHED case has complete first- and second-run evidence;
- every case record references only its own artifacts;
- all evidence hashes validate;
- no credential appears in retained artifacts;
- cases/contracts/seeds remain unchanged;
- all labels remain DRAFT_UNREVIEWED;
- evals/frozen does not exist;
- no ProdGuard product implementation exists.

============================================================
O. REVIEWS AND TRAJECTORY
============================================================

Do not overwrite the earlier blocked R3 review.

Create:

reviews/08_SQL_SERVER_RUNTIME_VALIDATION_RETRY.md

Include:

- environment;
- SQL Server version;
- SQL Server collation;
- sqlcmd identity/version;
- -r1 observed behavior;
- real HEX transport result;
- nine-case result matrix;
- first-run/second-run evidence;
- mismatches;
- infrastructure failures;
- cleanup;
- R4D-01 status;
- R4D-02 status;
- freeze recommendation.

Create:

trajectories/build/PHASE_R4E_CODEX_SQL_RETRY.md

Record:

- exact instruction;
- human authorization;
- starting commit;
- Docker actions;
- SQL actions;
- command IDs/evidence paths;
- results;
- failures;
- cleanup;
- human checkpoint;
- confirmation no model API/baseline/product implementation ran.

============================================================
P. COMMIT
============================================================

If all nine cases MATCHED:

commit subject:

test(eval): verify draft corpus on SQL Server 2022

If one or more cases MISMATCHED:

commit subject:

test(eval): record SQL Server corpus mismatches

If infrastructure blocks again:

commit subject:

test(eval): record SQL Server validation retry failure

Do not create evals/frozen yet.

Required final report:

- PASS / BLOCKED / MISMATCHED;
- branch;
- clean/dirty status;
- commit hash;
- SQL Server version;
- database collation;
- sqlcmd variant/version;
- pinned image digest;
- real HEX snapshot transport result;
- -r1 observed result;
- MATCHED count;
- MISMATCHED count;
- BLOCKED_BY_INFRASTRUCTURE count;
- per-case status 01,02,06–12;
- first-run evidence completeness;
- second-run evidence completeness;
- cleanup result;
- labels moved to SQLSERVER_VERIFIED;
- confirmation all labels remain DRAFT_UNREVIEWED;
- confirmation cases/contracts/seeds unchanged;
- confirmation evals/frozen absent;
- R4D-01 status;
- R4D-02 status;
- confirmation no model API/baseline/ProductGuard implementation ran.

If all nine are MATCHED, end exactly:

READY FOR FINAL CORPUS REVIEW AND FREEZE

Otherwise end exactly:

SQL VALIDATION REQUIRES REMEDIATION

Stop.
~~~

## Starting-state gate

The mandatory gate was run before any edit or live action:

```text
git status --short --branch
## main

git branch --show-current
main

git rev-parse HEAD
64bf5b35d4b936b541b7c55021031408d364d5ff
```

The working tree was clean, the branch and HEAD matched exactly, and the phase
continued without reset, clean, stash, amend, or history rewriting.

## Mandatory reads and corpus state

The following were read completely before launch:

- `reviews/07_R4C_TARGETED_REVIEW.md`
- `trajectories/review/PHASE_R4D_CLAUDE_CODE.md`
- `reviews/06_CODEX_HARNESS_REMEDIATION.md`
- `reviews/04_SNAPSHOT_HARNESS_REPAIR.md`
- `reviews/03_SQL_EXECUTION_VALIDATION.md`
- `evals/draft/validation/validate_runtime_live.py`
- `evals/draft/validation/validate_runtime.py`
- `evals/draft/validation/runtime_evidence.schema.json`
- `evals/draft/manifest.yaml`
- all scripts, contracts, seeds, and ground-truth records for cases 01, 02, 06,
  07, 08, 09, 10, 11, and 12

Confirmed before launch:

- 12 ground-truth labels were `DRAFT_UNREVIEWED`;
- exactly nine cases were `PENDING`;
- cases 03, 04, and 05 were `NOT_REQUIRED`;
- `evals/frozen` did not exist;
- no ProdGuard product implementation existed.

R4D review state was also confirmed: 0 P0, 0 P1, 2 P2, and 0 P3. R4D-01
and R4D-02 were non-blocking for the authorized live retry but blocking before
freeze.

## Pre-launch validation

### Metadata validator

Command:

```powershell
.\.venv\Scripts\python.exe -B .\evals\draft\validation\validate_draft.py
```

Exit code: 0. Summary:

```text
VALIDATOR_MODE: METADATA_ONLY_NO_SQL_EXECUTION
PYTHON_VERSION: 3.13.7
SQL_EXECUTION_VALIDATION: PENDING
DEPENDENCY_VERSION: jsonschema==4.26.0
DRAFT_CORPUS_STRUCTURE: PASS
JSON_SCHEMAS: 3 DRAFT7_VALID
JSON_YAML_DOCUMENTS: 25 SCHEMA_VALID
MANIFEST_CASES: 12
TAXONOMY_CELLS: 12 UNIQUE_COMPLETE
CHALLENGING_CASES: 1 case_12
GROUND_TRUTH_LABELS: 12 DRAFT_UNREVIEWED
EXECUTION_REQUIRED_CASES: 7 PENDING
EXECUTION_CONFIRMATION_CASES: 2 PENDING
STATIC_CLASSIFICATION_CASES: 3 NOT_REQUIRED
PRIVACY_CREDENTIAL_PATTERN_SCAN: PASS 53 PAYLOAD_FILES
FROZEN_CORPUS: NOT_CREATED
```

### Offline harness tests

Command:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s .\evals\draft\validation\tests -p 'test_*.py' -v
```

Exit code: 0. Complete summary:

```text
Ran 107 tests in 71.727s

OK
```

### Fixed-corpus digest

The repository's `_fixed_corpus_normalized_sha256()` was invoked directly.
Exit code: 0.

```text
FIXED_CORPUS_NORMALIZED_SHA256=1f5ac1add98afca7594daf2feb80a0316d5e18d9755a3ca105afbe611e1ed3e1
PINNED_FIXED_CORPUS_NORMALIZED_SHA256=1f5ac1add98afca7594daf2feb80a0316d5e18d9755a3ca105afbe611e1ed3e1
FIXED_CORPUS_DIGEST_CHECK=PASS
```

### Docker preflight

Read-only commands:

```text
docker version
docker context show
docker --context desktop-linux info --format "{{.ServerVersion}}"
docker --context desktop-linux ps -a --filter name=^/prodguard-r4-sqlserver-2022$
docker --context desktop-linux image inspect mcr.microsoft.com/mssql/server@sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89
```

Observed:

- Docker CLI and Engine: 28.3.2
- Docker Desktop: 4.44.3
- active context: `desktop-linux`
- daemon: responding
- conflicting exact validation containers: 0
- pinned image: present locally with the exact approved RepoDigest
- pre-run matching R4 containers, volumes, and networks: 0, 0, and 0
- host process SQL credential variables: absent
- authorization variable before the live wrapper: absent

### Static pre-run observations

Full-source inspection found two deterministic concrete/bundle-validator
incompatibilities not covered by the fake-adapter test suite:

1. the concrete sqlcmd identity command defaults its query purpose to
   `SQLCMD-IDENTITY`, while complete-bundle validation requires
   `SQLCMD_IDENTITY`;
2. the concrete command recorder includes all present allowlisted environment
   names, while complete-bundle validation requires the smaller exact base set
   for the identity command.

These were documented but not changed. The phase defined the live attempt as
the concrete adapter test, prohibited speculative corpus edits, and authorized
only one attempt. The actual attempt stopped earlier at readiness, so neither
latent bundle issue was exercised.

## Human authorization and exact live entry point

The human explicitly authorized one live attempt and supplied the exact
non-secret checkpoint value. It was set only for the child invocation and
removed in `finally`:

```powershell
$liveExitCode = 1
try {
    $env:PRODGUARD_CORPUS_EXECUTION_APPROVED = 'R4D'
    & .\.venv\Scripts\python.exe -B .\evals\draft\validation\validate_runtime_live.py
    $liveExitCode = $LASTEXITCODE
}
finally {
    Remove-Item Env:\PRODGUARD_CORPUS_EXECUTION_APPROVED -ErrorAction SilentlyContinue
}
```

This command was run exactly once. No retry occurred.

The authorization record retained `PRESENT_MATCHED`,
`is_security_credential=false`, and `identity_verified=false`. No CLI bypass or
alternate token was added.

## Docker and SQL actions

The concrete adapter:

1. verified Docker context `desktop-linux`;
2. verified the pinned image digest;
3. verified no fixed-name conflict;
4. started one fixed-name disposable container from the pinned image with a
   fresh transient harness-generated password;
5. ran the committed readiness poll;
6. stopped at the readiness gate;
7. inspected ownership/isolation for cleanup;
8. removed the uniquely owned container;
9. verified zero run-labelled container, volume, and network residue.

The isolation inspection proved `network=none`, zero published ports, zero
mounts, restart policy `no`, the pinned image, the fixed name, and the current
run label. Container ID, run ID, and credential values are not reproduced here.

No sqlcmd identity command ran. No authentication command ran. The database was
not created. No schema, seed, precondition, snapshot, submitted script,
postcondition, state-diff, second run, or cleanup SQL ran. Native SQL Server and
LocalDB were not contacted.

## Live result

Exit code: 1.

```json
{"adapter_constructed":true,"authorization":{"identity_verified":false,"is_security_credential":false,"status":"PRESENT_MATCHED","variable_name":"PRODGUARD_CORPUS_EXECUTION_APPROVED"},"blocked_step":"06_wait_for_readiness","cases":[],"cleanup_status":"PASS","failure_classification":"INFRASTRUCTURE_FAILURE","residue_status":"PASS","status":"BLOCKED","steps":["01_verify_repository_and_corpus_hashes","02_verify_docker_context","03_verify_pinned_image_digest","04_verify_no_conflicting_container","05_start_one_isolated_container","15_cleanup_in_finally","16_verify_zero_residue"]}
```

Evidence root:

`artifacts/results/r4d-runtime-validation/run-c998a8c44c4c4f39bcda0aaac53e0578`

The root did not exist before the live command and was generated by the
committed adapter. It contains 48 files totaling 31,967 bytes.

## Command IDs and evidence paths

Each command directory contains `command.json`, `result.json`, `stdout.txt`,
and `stderr.txt`. The paths below are relative to the evidence root.

| Sequence | Operation | Command ID | Result | Evidence directory |
|---:|---|---|---|---|
| 1 | Docker context | `cmd-000001-3f5f23b3cead4e20a59db27347fbc722` | exit 0 | `commands/cmd-000001-3f5f23b3cead4e20a59db27347fbc722/` |
| 2 | Image digest | `cmd-000002-a9f9b3cee0784da5b0d88683ed9be05e` | exit 0 | `commands/cmd-000002-a9f9b3cee0784da5b0d88683ed9be05e/` |
| 3 | Container conflict | `cmd-000003-f7625d2573d644f2a89d9f36a4d8cf86` | exit 0 | `commands/cmd-000003-f7625d2573d644f2a89d9f36a4d8cf86/` |
| 4 | Container start | `cmd-000004-a158dcce6aa2435d8f76e9aa86cb3c3c` | exit 0 | `commands/cmd-000004-a158dcce6aa2435d8f76e9aa86cb3c3c/` |
| 5 | Readiness | `cmd-000005-798829e3487d4bda8f2f34be10083a13` | exit 0; rejected for nonempty stderr | `commands/cmd-000005-798829e3487d4bda8f2f34be10083a13/` |
| 6 | Owned-container list | `cmd-000006-071bfc24547f45378078abe24c8fb70d` | exit 0 | `commands/cmd-000006-071bfc24547f45378078abe24c8fb70d/` |
| 7 | Isolation inspection | `cmd-000007-5b4b01acf36a4d05aec637755e4fec7c` | exit 0 | `commands/cmd-000007-5b4b01acf36a4d05aec637755e4fec7c/` |
| 8 | Container cleanup | `cmd-000008-40cad005b79e46778ee4bd34ac578cfa` | exit 0 | `commands/cmd-000008-40cad005b79e46778ee4bd34ac578cfa/` |
| 9 | Container residue | `cmd-000009-87e2222a18d6415c945c4084afe34d80` | exit 0; empty | `commands/cmd-000009-87e2222a18d6415c945c4084afe34d80/` |
| 10 | Volume residue | `cmd-000010-afd9a52c6b894f86838bb0a8d981bcbd` | exit 0; empty | `commands/cmd-000010-afd9a52c6b894f86838bb0a8d981bcbd/` |
| 11 | Network residue | `cmd-000011-b3a0aaf5db2b4520a2a677bde1807a6f` | exit 0; empty | `commands/cmd-000011-b3a0aaf5db2b4520a2a677bde1807a6f/` |

Additional run evidence:

- `authorization.json`
- `run/corpus_identity.json`
- `run/cleanup.json`
- `run/residue_verification.json`

## Failure encountered

The readiness command's committed shell loop checks
`/var/opt/mssql/log/errorlog` until the ready marker appears. It exited 0 after
16,437 ms, which the committed loop can do only after finding the marker.
Before the file existed, six polling attempts retained this sanitized stderr:

```text
grep: /var/opt/mssql/log/errorlog: No such file or directory
```

Retained/sanitized stderr size was 366 bytes and SHA-256 was
`dcc1fa4aadfef30397d547dde881436f6ff62612c6c5515a4632ce9786dd5e15`.
The adapter's default success predicate requires stderr to be empty. It
therefore rejected the otherwise exit-0 readiness command and classified the
global step as `INFRASTRUCTURE_FAILURE`.

The one-attempt checkpoint was exhausted. No code or corpus content was changed
and the command was not rerun.

The harness produced no per-case records or retained per-case classifications.
For required phase reporting, all nine pending cases receive the derived status
`BLOCKED_BY_INFRASTRUCTURE` at the shared pre-case gate, with 0 `MATCHED` and 0
`MISMATCHED`. This does not imply that any case started or that the harness
wrote those nine classifications.

## Cleanup and residue

Cleanup executed from `finally` and passed. Retained evidence says
`OWNED_CONTAINER_REMOVED` and `zero_validation_residue=true`.

Independent post-run read-only checks returned:

```powershell
docker --context desktop-linux ps -a -q --filter 'name=^/prodguard-r4-sqlserver-2022$'
docker --context desktop-linux ps -a -q --filter 'label=com.prodguard.phase=R4'
docker --context desktop-linux volume ls -q --filter 'label=com.prodguard.phase=R4'
docker --context desktop-linux network ls -q --filter 'label=com.prodguard.phase=R4'
```

```text
EXACT_VALIDATION_CONTAINER_COUNT=0
PRODGUARD_R4_CONTAINER_COUNT=0
PRODGUARD_R4_VOLUME_COUNT=0
PRODGUARD_R4_NETWORK_COUNT=0
PROCESS_ENV_MSSQL_SA_PASSWORD_PRESENT=False
PROCESS_ENV_MSSQL_PASSWORD_PRESENT=False
PROCESS_ENV_SQLCMDPASSWORD_PRESENT=False
PROCESS_ENV_PRODGUARD_CORPUS_EXECUTION_APPROVED_PRESENT=False
```

No managed-memory-erasure claim is made.

## Post-run validation commands and outputs

### Metadata validator

The direct Python metadata validator was rerun. Exit code 0. It again reported
12 draft labels, nine pending execution/confirmation cases, three
`NOT_REQUIRED` cases, the privacy scan passing across 53 payload files, and no
frozen corpus.

### Runtime schema self-check

Command:

```powershell
.\.venv\Scripts\python.exe -B .\evals\draft\validation\validate_runtime.py
```

Exit code 0:

```text
RUNTIME_HARNESS_MODE: R4C_OFFLINE_ONLY
LIVE_SQL_EXECUTION: REFUSED_REQUIRES_SEPARATE_HUMAN_AUTHORIZATION
FUTURE_SQL_IDENTITY: SA_DISPOSABLE_SYNTHETIC_CONTAINER_ONLY_NOT_PRODUCTION_GUIDANCE
RUNTIME_HARNESS_SELF_CHECK: PASS
PENDING_FIXED_CASES: 9
DOCKER_SQL_SQLCMD_API_EXECUTION: NOT_INVOKED
```

This post-run self-check did not perform live execution.

### Evidence schema/path/hash validation

A read-only in-process validator used the committed strict JSON loader,
`validate_runtime_record`, fixed corpus catalog, and SHA-256 functions. Its
corrected run exited 0:

```text
RUNTIME_SCHEMA_RECORDS_VALIDATED=22
COMMAND_RESULT_PAIRS_VALIDATED=11
STREAM_HASHES_VALIDATED=22
SUPPORT_RECORDS_VALIDATED=4
CORPUS_ARTIFACT_HASHES_VALIDATED=45
CASE_RUNTIME_VALIDATION_RECORDS=0
EVIDENCE_PATH_BOUNDARIES=PASS
EVIDENCE_PATH_VALIDATOR=PASS
```

Zero case records is the expected retained state for this pre-case blocked run,
not proof of case completion.

### Credential/privacy scan

A read-only evidence scan exited 0:

```text
EVIDENCE_FILES_SCANNED=48
COMMAND_RECORD_SECRET_INVARIANTS=PASS
RESULT_RECORD_SECRET_INVARIANTS=PASS
BEARER_TOKEN_MATCHES=0
CREDENTIALED_URI_MATCHES=0
OPENAI_KEY_SHAPE_MATCHES=0
PRIVATE_KEY_MATCHES=0
PROVIDER_KEY_NAME_MATCHES=0
SQL_PASSWORD_ASSIGNMENT_MATCHES=0
EVIDENCE_CREDENTIAL_PRIVACY_SCAN=PASS
```

No secret value was printed, inspected, logged, persisted, hashed, or exposed by
the operator. The retained command metadata contains environment-variable names
only and explicitly records `sensitive_values_retained=false`.

After staging the two documents, exact evidence root, and byte-preservation
attribute, all 51 staged blobs were scanned independently. The staged scan also
passed with zero secret-shape, credentialed-URI, private-user-path, or SQL
password-assignment matches.

### Git and corpus checks

Before documentation was added:

```text
git status --short --branch
## main

git diff --name-only
<empty>

git diff -- evals/draft/cases evals/draft/contracts evals/draft/fixtures/seeds evals/draft/ground_truth evals/draft/manifest.yaml
<empty>

FROZEN_EXISTS=False
```

The evidence root is covered by repository ignore rule
`.gitignore:27:**/artifacts/results/*`; it is force-added only at the exact
generated run path because this phase explicitly requires committing runtime
evidence. The ignore policy itself is not changed. Because this checkout has
`core.autocrlf=true`, a new narrowly scoped `.gitattributes` rule marks
`/artifacts/results/r4d-runtime-validation/**` as `-text`. This preserves the
exact generated bytes and keeps the retained SHA-256 values reproducible after
checkout; it does not modify the evidence content.

The staged Git blobs were compared byte-for-byte with all 48 generated files,
and the 22 staged stdout/stderr blobs were rechecked against their staged result
records:

```text
INDEX_EVIDENCE_BLOBS_EXACT=48
INDEX_STREAM_HASHES_VALIDATED=22
GIT_EVIDENCE_BYTE_PRESERVATION=PASS
GIT_EVIDENCE_BYTE_PRESERVATION_EXIT_CODE=0
```

## Diagnostic commands that did not pass

The following non-live, read-only diagnostic mistakes were encountered and
corrected without changing evidence:

1. `validate_runtime.py --help` exited 1 because the offline self-check accepts
   no arguments. It was then run correctly without arguments and passed.
2. The first ad hoc evidence validator referenced the nonexistent class name
   `FixedCorpusLoader`, exited 1, and made no changes. It was corrected to the
   committed `FixedCorpusCatalog` name and passed all evidence checks.
3. One evidence key-shape query used a literal run path and transiently received
   a path-not-found response. Re-resolving the sole directory from its parent
   immediately confirmed the same run and all 48 files; no evidence was
   recreated or altered.

These diagnostics did not invoke Docker, sqlcmd, SQL Server, LocalDB, a model
API, or the live entry point.

## R4D findings

- **R4D-01: OPEN, partially exercised.** Concrete context, image, conflict,
  start, readiness, cleanup, and residue paths were live-tested. The adapter
  failed before sqlcmd/SQL/case paths and did not complete the nine-case
  sequence, so the finding cannot close.
- **R4D-02: OPEN.** Neither outer generic handler was exercised. The readiness
  failure followed the classified adapter-error path. The small exception-type
  diagnostic remediation remains required before freeze.

## Files created

- `.gitattributes` — exact-byte preservation for R4 runtime evidence only
- `artifacts/results/r4d-runtime-validation/run-c998a8c44c4c4f39bcda0aaac53e0578/`
  — generated retained evidence, 48 files
- `reviews/08_SQL_SERVER_RUNTIME_VALIDATION_RETRY.md`
- `trajectories/build/PHASE_R4E_CODEX_SQL_RETRY.md`

No case, contract, seed, ground-truth label, taxonomy, disposition, severity,
line range, manifest, runtime harness source, or test was modified. No
`execution_validation` value moved to `SQLSERVER_VERIFIED`.

## Human checkpoint and final result

The one approved R4E attempt has been consumed. A future retry requires:

1. targeted offline remediation and regression tests for the observed readiness
   stderr defect;
2. reconciliation and tests for the two latent concrete/bundle provenance
   incompatibilities;
3. continued remediation of the two open R4D P2 findings as appropriate before
   freeze;
4. a new explicit human authorization checkpoint for any additional live run.

No OpenAI or other model API, baseline, native SQL Server, LocalDB, production
or employer/client database, private data source, or ProdGuard product
implementation was used.

**PHASE_R4E_RESULT: BLOCKED**

**Required terminal status:** `SQL VALIDATION REQUIRES REMEDIATION`
