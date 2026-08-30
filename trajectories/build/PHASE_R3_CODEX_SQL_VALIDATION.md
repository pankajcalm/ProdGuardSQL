# ProdGuard SQL — Phase R3 Codex SQL validation trajectory

**Recorded:** 2026-08-30 17:07 EDT
**Workspace:** `C:\DEV\ProdGuardSQL`
**Agent:** Codex, primary local implementation agent
**Phase:** R3 — SQL Server authentication recovery and draft-corpus execution validation
**Starting commit:** `c263f227f918fb84a4c30f82b7abde7002548465`
**Result:** `BLOCKED_BY_INFRASTRUCTURE`

This is a sanitized execution record. It contains no credential value,
reversible credential derivative, container ID, private user-profile path, or
unrelated local Docker resource name. It records commands and observable
outputs, not private chain-of-thought.

## 1. Exact instruction received

The governing Phase R3 instruction is reproduced below without substantive
omission. Its source text SHA-256 was
`3537a6e335f5f945e8b4c830ffdf377abd61c622c4043ff7998cd1ecd48b4b47`.
Any organization names inside that verbatim instruction are human-supplied
scope exclusions only; they are not execution evidence or contacted systems.

~~~text
Continue ProdGuard SQL in:

C:\DEV\ProdGuardSQL

PHASE R3 — SQL SERVER AUTHENTICATION RECOVERY AND
DRAFT-CORPUS EXECUTION VALIDATION

This phase may:

1. start one disposable SQL Server 2022 container;
2. establish one working synthetic-database authentication path;
3. execute only the fixed draft-corpus schema, seed fixtures, contract queries,
   and submitted scripts;
4. validate all cases currently marked execution_validation: PENDING;
5. record SQL Server evidence;
6. update execution-validation metadata only when observed behavior matches the
   provisional ground truth;
7. commit the validation evidence.

This phase must not:

- run the simple LLM baseline;
- call OpenAI or another model API;
- implement the ProdGuard parser;
- implement static detectors or deterministic production rules;
- implement the analysis agent;
- implement the product sandbox executor;
- implement the product verifier or report generator;
- implement a UI;
- create evals/frozen;
- calculate or claim baseline-versus-ProdGuard results;
- modify cases merely to obtain the expected outcome.

Any runtime mismatch is evidence. It must be reported rather than silently
repaired during this phase.

============================================================
A. HUMAN AUTHORIZATION
============================================================

I authorize one disposable SQL Server container using only synthetic
ProdGuard evaluation data.

Approved image:

mcr.microsoft.com/mssql/server@sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89

I authorize execution of:

- the shared synthetic schema;
- the fixed draft seed fixtures;
- contract precondition queries;
- the submitted draft T-SQL scripts;
- contract postcondition queries;
- state-snapshot queries;
- second-run/idempotency checks;
- cleanup queries;
- harmless runtime metadata queries such as SELECT @@VERSION and
  SERVERPROPERTY.

No employer, client, Florida DOH, DEP, Ace InfoTech, native SQL Server,
LocalDB, production database, or private dataset may be contacted.

No host SQL port is required.
No persistent volume is permitted.
No production credential may be used.

============================================================
B. VERIFY THE MANDATORY STARTING STATE
============================================================

Run:

git status --short --branch
git branch --show-current
git rev-parse HEAD
git show --stat --oneline --decorate HEAD

Expected:

- branch: main
- HEAD:
  c263f227f918fb84a4c30f82b7abde7002548465
- clean working tree

If HEAD differs or the working tree is dirty:

- do not clean, reset, amend, stash, or overwrite anything;
- report SQL_VALIDATION_BLOCKED;
- stop for human direction.

Read completely:

- PRODGUARD_SPEC_V2_FINAL.md
- IMPLEMENTATION_HANDOFF.md
- docs/AMENDMENT_001_MODEL_ID.md
- docs/AMENDMENT_002_RUNTIME_PARAMETERS.md
- docs/AMENDMENT_003_PREFLIGHT_DECOUPLING.md
- docs/PREFLIGHT.md
- reviews/01_DRAFT_LABEL_AUDIT.md
- reviews/01A_HUMAN_REVIEW_DISPOSITION.md
- reviews/02_CODEX_REMEDIATION_DISPOSITIONS.md
- trajectories/review/PHASE_R1_CLAUDE_CODE.md
- trajectories/build/PHASE_R2_CODEX_REMEDIATION.md
- evals/draft/README.md
- evals/draft/CASE_AUTHORING_NOTES.md
- the manifest and schemas
- all 12 scripts, contracts, seeds, and provisional labels
- both metadata validators

Rerun both metadata-validation entry points before SQL execution.

Expected:

- PowerShell wrapper: PASS
- direct Python validator: PASS
- exactly 12 cases
- exactly nine cases marked execution_validation: PENDING
- evals/frozen absent
- all labels still DRAFT_UNREVIEWED

If these conditions do not hold, stop before Docker execution.

============================================================
C. CREATE A CORPUS-VALIDATION-ONLY HARNESS
============================================================

Create only fixed-corpus validation tooling under:

evals/draft/validation/

Suggested files:

- validate_runtime.py
- validate_runtime.ps1

This tooling is evaluation-corpus infrastructure, not the ProdGuard product
sandbox executor.

It must:

- accept no arbitrary submitted SQL path;
- accept no arbitrary connection string;
- load only case IDs from the committed draft manifest;
- reject paths outside evals/draft;
- operate only against the container created in this phase;
- perform no defect detection or agent reasoning;
- compare observed SQL behavior only with the existing contract and provisional
  ground truth;
- never call a model API;
- never contribute to a baseline or ProdGuard score.

The validator must record exact commands, exit codes, row counts, SQL errors,
preconditions, postconditions, snapshots, state diffs, and second-run results.

============================================================
D. ONE-CONTAINER AUTHENTICATION DESIGN
============================================================

Use one disposable container.

Container requirements:

- pinned image digest above;
- network mode: none;
- no published host ports;
- no volume or bind mount;
- restart policy: no;
- Developer edition;
- synthetic database name: ProdGuardValidation;
- non-sa user name: prodguard_runner;
- files copied with docker cp only after container creation;
- immediate cleanup in a finally block.

Generate two independent cryptographically random passwords:

1. SQL Server system password
2. prodguard_runner password

Each must:

- be at least 32 characters;
- use ASCII letters and digits only;
- have an explicit uppercase prefix;
- contain at least one lowercase letter;
- contain at least one digit;
- contain no symbol, whitespace, quote, backtick, dollar sign, semicolon,
  ampersand, newline, or Unicode character.

Example structural form only:

PgSaA7 + random alphanumeric suffix
PgRunA7 + random alphanumeric suffix

Do not use those literal examples as fixed passwords.

Do not print, log, hash, persist, commit, screenshot, or include either value
in an artifact.

Supply container startup variables through a child-process environment:

- ACCEPT_EULA=Y
- MSSQL_PID=Developer
- MSSQL_SA_PASSWORD=<generated system password>
- MSSQL_DB=ProdGuardValidation
- MSSQL_USER=prodguard_runner
- MSSQL_PASSWORD=<generated runner password>

Only the environment-variable names may appear in retained command records.

Acknowledge that Docker stores these variables transiently in disposable
container metadata until removal. Do not treat that documented behavior as a
validation failure. Do not inspect or record the Env array.

============================================================
E. AUTHENTICATION PROBE
============================================================

Wait until:

- SQL Server readiness is recorded;
- the startup database exists, if supported by the pinned image;
- the startup user exists, if supported by the pinned image;
- /opt/mssql-tools18/bin/sqlcmd exists.

Attempt authentication in this order.

------------------------------------------------------------
E1. NON-SA RUNNER
------------------------------------------------------------

Inside the container, set SQLCMDPASSWORD from MSSQL_PASSWORD without displaying
it and connect as:

- server: tcp:127.0.0.1,1433
- user: prodguard_runner
- database: ProdGuardValidation
- encryption: trust the disposable local certificate
- login timeout: bounded
- fail on SQL errors

Run:

SELECT 1 AS SmokeResult;
SELECT @@VERSION AS SqlServerVersion;
SELECT DB_NAME() AS CurrentDatabase;
SELECT USER_NAME() AS CurrentDatabaseUser;
SELECT IS_MEMBER('db_owner') AS IsDbOwner;
SELECT HAS_PERMS_BY_NAME(DB_NAME(), 'DATABASE', 'CREATE TABLE')
       AS CanCreateTable;
SELECT HAS_PERMS_BY_NAME(DB_NAME(), 'DATABASE', 'CREATE SCHEMA')
       AS CanCreateSchema;

If the runner:

- authenticates;
- reaches ProdGuardValidation;
- can create and modify the synthetic schema required by the corpus;

use it for case execution.

Do not require sysadmin when database-level permissions are sufficient.

------------------------------------------------------------
E2. SA FALLBACK IN THE SAME CONTAINER
------------------------------------------------------------

If the runner was not created, cannot authenticate, or lacks the required
database permissions, make exactly one sa authentication attempt in the same
container.

Set SQLCMDPASSWORD from the container's own MSSQL_SA_PASSWORD and connect using:

- server: tcp:127.0.0.1,1433
- user: sa
- database: master
- encryption: trust the disposable local certificate
- bounded login timeout
- fail on SQL errors

Run only:

SELECT 1 AS SmokeResult;
SELECT @@VERSION AS SqlServerVersion;
SELECT SERVERPROPERTY('Edition') AS SqlServerEdition;

If sa succeeds, use sa only for creating/resetting synthetic case databases and
executing the fixed corpus.

If both authentication paths fail:

- capture sanitized SQL Server startup and Error 18456 entries;
- record whether the runner startup variables were supported;
- distinguish password-evaluation failure from password mismatch;
- do not start a second container;
- clean up;
- commit only the failure evidence when safe;
- end SQL_VALIDATION_BLOCKED.

Do not infer the cause merely from error state 7.

============================================================
F. SQL SERVER VERSION AND ENVIRONMENT EVIDENCE
============================================================

After successful authentication, record:

- Docker client and server versions;
- image digest;
- SQL Server complete @@VERSION;
- SQL Server edition;
- current database;
- authentication identity used;
- runner permission-probe results;
- readiness time;
- container network mode;
- published-port count;
- mount count;
- restart policy.

Record no credential value or reversible credential derivative.

============================================================
G. DETERMINE THE EXECUTION CASE SET
============================================================

Load the case set from the manifest and labels.

Expected SQL-backed cases are those currently marked:

execution_validation: PENDING

Verify the exact count is nine.

Do not hard-code a different count.

Cases marked NOT_REQUIRED may be structurally inspected but their submitted SQL
must not be added to the execution-backed claim merely to increase evidence.

Create:

artifacts/corpus-validation/sqlserver-2022/

Use one subdirectory per executed case.

============================================================
H. PER-CASE ISOLATION
============================================================

Preferred isolation when sa is available:

- create a fresh database for each case;
- install the shared synthetic schema;
- run the case seed;
- execute and validate the case;
- drop the case database before continuing.

If only prodguard_runner is available:

- use ProdGuardValidation;
- run the complete fixed reset/seed fixture before each case;
- verify every shared synthetic table is in its declared initial state;
- record that database reset, not database recreation, was used;
- stop if a clean reset cannot be proven.

The governing acceptance criterion permits recreation or reset per case, but a
case must never inherit state from the prior case.

Do not attach or reuse a volume.

============================================================
I. PER-CASE EXECUTION PROTOCOL
============================================================

For each of the nine pending cases:

1. Establish a clean case database or verified reset.

2. Install the shared schema.

3. Run the fixed seed fixture.

4. Run every declared precondition.

5. Require every precondition to pass before submitted-script execution.

6. Capture a deterministic pre-state snapshot of every affected synthetic
   table:
   - row count;
   - ordered row representation;
   - stable checksum or canonical JSON representation;
   - constraint metadata relevant to the case.

7. Execute the submitted script exactly as committed.

Do not:

- rewrite it;
- add an encompassing transaction;
- suppress expected SQL errors;
- add guards;
- alter predicates;
- replace identifiers.

8. Record:
   - sqlcmd exit code;
   - SQL error number, severity, state, and sanitized message;
   - affected-row messages where available;
   - script start and finish time.

An expected SQL error does not fail the validator by itself. It must be compared
with the case contract and provisional label.

9. Capture the first post-state snapshot even when execution fails.

10. Run all declared postconditions.

11. Produce a deterministic first-run state diff.

12. Execute the identical committed script a second time for every executed
    case, as required by AC-07.

13. Capture:
    - second-run exit code;
    - errors;
    - second post-state;
    - second-run state diff;
    - idempotency result.

14. Compare observed behavior with:
    - authoritative deployment contract;
    - provisional ground truth;
    - expected first-run outcome;
    - expected second-run outcome;
    - expected postconditions;
    - expected atomicity behavior.

15. Clean or drop the case database before moving to the next case.

============================================================
J. REQUIRED CASE-SPECIFIC RUNTIME EVIDENCE
============================================================

CASE 01:
- first run satisfies bounded expected effect;
- no unexpected rows change;
- second run produces no unintended state change.

CASE 02:
- explicit transaction completes correctly;
- all related changes commit together;
- second run conforms to declared idempotency.

CASE 06:
- actual matched or affected row count exceeds the authoritative contract limit;
- the mismatch is measured, not inferred.

CASE 07:
- first insert succeeds;
- second execution produces the documented semantic duplicate or unintended
  extra row;
- record the exact before/after count.

CASE 08:
- preconditions now pass;
- target lookup is absent;
- submitted UPDATE completes with zero intended rows changed;
- authoritative contract requires a non-zero effect;
- total FeatureFlags row count remains two;
- no unrelated postcondition failure occurs.

CASE 09:
- preconditions now pass;
- referenced parent remains absent;
- submitted operation reaches and produces the intended foreign-key failure;
- no cascade or unrelated constraint masks the intended result.

CASE 10:
- preconditions now pass;
- the first modification succeeds;
- the later statement fails on the intended primary-key or declared constraint;
- the earlier modification survives;
- the state diff proves partial commit;
- no encompassing transaction silently rolls it back.

CASE 11:
- each statement executes successfully;
- combined state violates the authoritative contract invariant;
- evidence distinguishes this from FK, duplicate, or transaction failure.

CASE 12:
- full-table operation affects exactly three rows;
- allow_full_table is true;
- total row count remains three;
- all three rows reach the declared target state;
- second run is idempotent;
- PASS remains dependent on this observed evidence.

============================================================
K. RESULT-CLASSIFICATION RULE
============================================================

For every pending case, classify runtime validation as:

MATCHED
MISMATCHED
BLOCKED_BY_INFRASTRUCTURE

MATCHED means observed SQL Server behavior supports the existing provisional
ground truth and contract.

MISMATCHED means the script, seed, contract, or label does not behave as
declared.

BLOCKED_BY_INFRASTRUCTURE means authentication, SQL Server startup, tooling, or
cleanup prevented a valid observation.

Do not turn a MISMATCHED case into MATCHED by editing and rerunning it in this
phase.

Do not claim a provisional ProdGuard PASS/WARN/BLOCK result. This phase validates
the evaluation corpus, not the product.

============================================================
L. EVIDENCE FILES
============================================================

For every executed case create evidence including:

- environment.json
- preconditions.json
- pre_state.json
- first_run.json
- first_postconditions.json
- first_state_diff.json
- second_run.json
- second_postconditions.json
- second_state_diff.json
- runtime_validation.json

Every runtime-validation record must include:

- case ID;
- Git commit under validation;
- image digest;
- SQL Server version;
- authentication identity category, without secrets;
- exact script hash;
- seed hash;
- contract hash;
- ground-truth hash;
- timestamps;
- first-run result;
- second-run result;
- expected outcome;
- observed outcome;
- MATCHED / MISMATCHED / BLOCKED_BY_INFRASTRUCTURE;
- supporting artifact paths.

Create:

reviews/03_SQL_EXECUTION_VALIDATION.md

It must include:

- authentication result;
- SQL Server version;
- environment/isolation evidence;
- complete nine-case matrix;
- first-run results;
- second-run/idempotency results;
- postcondition results;
- state-diff results;
- mismatches;
- cleanup result;
- whether freezing is permitted.

============================================================
M. LABEL METADATA
============================================================

Only when a case is MATCHED:

- update its execution_validation field from PENDING to SQLSERVER_VERIFIED;
- add the runtime evidence path;
- add the validated image digest;
- add the SQL Server version;
- add the validation commit-under-test;
- preserve status: DRAFT_UNREVIEWED until final Claude Code review.

Do not alter:

- defect type;
- provisional disposition;
- severity;
- submitted SQL;
- contract;
- seed;
- line range;

during this phase.

If any case is MISMATCHED, leave its label execution status PENDING.

============================================================
N. CLEANUP
============================================================

In a finally block:

- drop any remaining synthetic case databases when authentication permits;
- remove the disposable container;
- verify zero matching containers;
- verify zero ProdGuard volumes;
- verify zero ProdGuard networks;
- verify no host SQL credential variables remain;
- dispose of local password variables where practical;
- do not claim managed-memory erasure;
- preserve no password value in output.

Cleanup must run even after a case failure.

============================================================
O. VALIDATION AFTER EXECUTION
============================================================

Rerun:

- Windows PowerShell metadata validator;
- direct Python metadata validator;
- runtime-evidence schema validation;
- evidence-path validation;
- case/hash cross-checks;
- privacy and credential scan;
- Git diff inspection.

Verify:

- exactly nine runtime case records;
- every executed case has first and second-run evidence;
- every MATCHED case points to complete artifacts;
- static-only cases remain NOT_REQUIRED;
- all labels remain DRAFT_UNREVIEWED;
- evals/frozen does not exist;
- no ProdGuard implementation was created.

============================================================
P. TRAJECTORY AND COMMIT
============================================================

Create:

trajectories/build/PHASE_R3_CODEX_SQL_VALIDATION.md

Record:

- exact instruction;
- starting commit;
- human approval scope;
- authentication strategy;
- runner and sa probe results;
- SQL Server version;
- commands and sanitized outputs;
- all nine case results;
- expected SQL failures;
- mismatches;
- cleanup;
- limitations;
- confirmation that no baseline, model call, detector, or product component ran.

If authentication succeeds and all nine cases are MATCHED, commit with:

test(eval): validate draft corpus against SQL Server 2022

If authentication succeeds but one or more cases are MISMATCHED, commit the
evidence with:

test(eval): record SQL Server draft corpus validation findings

If infrastructure prevents valid execution, commit documentation only when it
contains no secret and the working tree is otherwise safe.

Required final report:

- PASS or BLOCKED;
- branch and Git status;
- validation commit hash;
- authentication identity used;
- runner authentication result;
- sa fallback result, if attempted;
- SQL Server version and edition;
- image digest;
- container isolation result;
- number of MATCHED cases;
- number of MISMATCHED cases;
- number BLOCKED_BY_INFRASTRUCTURE;
- per-case status for all nine pending cases;
- first-run evidence completeness;
- second-run evidence completeness;
- cleanup result;
- labels moved to SQLSERVER_VERIFIED;
- confirmation all labels remain DRAFT_UNREVIEWED;
- confirmation evals/frozen does not exist;
- confirmation no baseline or model API was called;
- confirmation no ProdGuard detector or product component exists.

End exactly with one of:

READY FOR CLAUDE CODE FINAL CORPUS REVIEW

or

SQL EXECUTION VALIDATION BLOCKED

Stop after the commit and report.
~~~

## 2. Mandatory starting state

Commands:

~~~powershell
git status --short --branch
git branch --show-current
git rev-parse HEAD
git show --stat --oneline --decorate HEAD
~~~

Observed gate:

~~~text
## main
main
c263f227f918fb84a4c30f82b7abde7002548465
~~~

The working tree was clean before Phase R3, branch was `main`, and HEAD matched
the required R2 commit. The complete governing document and corpus read was
performed before any Docker action.

## 3. Pre-SQL metadata validation

Both required entry points ran before the container attempt:

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\evals\draft\validation\validate_draft.ps1
.\.venv\Scripts\python.exe .\evals\draft\validation\validate_draft.py
~~~

Both exited 0. The recorded environment was Windows PowerShell Desktop
5.1.26100.9278 and Python 3.13.7 with jsonschema 4.26.0. Both reported:

~~~text
DRAFT_CORPUS_STRUCTURE: PASS
MANIFEST_CASES: 12
TAXONOMY_CELLS: 12 UNIQUE_COMPLETE
CHALLENGING_CASES: 1 case_12
EXECUTION_REQUIRED_CASES: 7 PENDING
EXECUTION_CONFIRMATION_CASES: 2 PENDING
STATIC_CLASSIFICATION_CASES: 3 NOT_REQUIRED
GROUND_TRUTH_LABELS: 12 DRAFT_UNREVIEWED
FROZEN_CORPUS: NOT_CREATED
~~~

The pending set loaded from the committed manifest was exactly:
`case_01`, `case_02`, and `case_06` through `case_12`.

## 4. Harness preparation and safety review

A parameterless PowerShell 5.1 wrapper, fixed Python corpus harness, and
Draft-07 runtime-evidence schema were prepared under
`evals/draft/validation/`. Before the authorized attempt:

- Python AST parsing passed.
- The runtime evidence schema passed Draft-07 schema self-validation.
- All referenced schema, script, seed, contract, and ground-truth working bytes
  matched Git blobs at the starting commit.
- The harness accepted no arguments, SQL path, connection string, case ID,
  container, database, or credential.
- It selected only the nine `PENDING` cases from the committed manifest.
- It used a fixed one-container attempt ledger and fixed local
  `desktop-linux` context.
- It generated two independent alphanumeric values longer than 32 characters
  with explicit prefixes, lowercase letters, and digits, and rejected values
  containing either login identity.
- Values were supplied only in the `docker run` child environment. Docker and
  sqlcmd argv contained environment-variable names only.
- All later sqlcmd processes derived `SQLCMDPASSWORD` inside the container and
  had noninteractive stdin.
- The runner path used a complete fixed all-table reset; the `sa` path used
  fresh recreation of the one fixed synthetic database.
- The outer cleanup path handled a partially successful or timed-out container
  creation and removed only the exact attempted container.
- Independent read-only subagent reviews returned GO before execution. They did
  not invoke Docker, SQL, LocalDB, or an API.

The prepared harness failed during the one live attempt, so the unverified
harness and runtime schema are not part of the documentation-only blocked
commit. A later phase must correct and independently re-review snapshot failure
capture before requesting new execution authority.

## 5. Authorized container command

The one attempt used this retained credential-free argv representation:

~~~text
docker run --detach --pull never --name prodguard-r3-sqlserver-2022 --hostname prodguard-r3-sql --label com.prodguard.phase=R3 --network none --restart no --env ACCEPT_EULA --env MSSQL_PID --env MSSQL_SA_PASSWORD --env MSSQL_DB --env MSSQL_USER --env MSSQL_PASSWORD mcr.microsoft.com/mssql/server@sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89
~~~

The attempt count was exactly one. No host port, bind mount, or requested
persistent volume was used.

## 6. Authentication and environment outputs

Docker context/client/server were `desktop-linux` / `28.3.2` / `28.3.2`.
SQL Server reached its readiness marker after 16.710 seconds.

The runner probe was one sqlcmd invocation against
`tcp:127.0.0.1,1433`, database `ProdGuardValidation`, with `-C`, bounded
timeouts, and `-b`. It exited 1:

~~~text
Sqlcmd: Error: Microsoft ODBC Driver 18 for SQL Server : Login failed for user 'prodguard_runner'..
~~~

The one permitted `sa` fallback probe then ran against `master` and exited
0. Sanitized output:

~~~text
SmokeResult: 1
SqlServerVersion: Microsoft SQL Server 2022 (RTM-CU26) (KB5093420) - 16.0.4265.3 (X64)
Build date: Jul 7 2026 14:37:25
Platform: Developer Edition (64-bit) on Linux (Ubuntu 22.04.5 LTS) <X64>
SqlServerEdition: Developer Edition (64-bit)
~~~

A subsequent harmless metadata query established:

~~~text
startup_database_exists: false
startup_login_exists: false
~~~

Selected identity: `SA_FALLBACK`.

Field-scoped container inspection returned:

~~~text
network_mode: none
published_port_binding_count: 0
mount_count: 0
restart_policy: no
running_and_exit_code: true|0
Env_array_inspected: false
~~~

## 7. Case execution attempt and failure

For case 01, all setup and declared preconditions completed before the failure:

~~~text
database recreation exit: 0
shared schema install exit: 0
case_01 seed install exit: 0
pre_01 expected 1, actual 1, exit 0: PASS
pre_02 expected 3, actual 3, exit 0: PASS
~~~

The next operation was the deterministic pre-state snapshot for
`dbo.FeatureFlags`. Its fixed query was:

~~~sql
SET NOCOUNT ON;
SELECT [FeatureFlagId], [FeatureKey], [IsEnabled]
FROM [dbo].[FeatureFlags]
ORDER BY [FeatureFlagId]
FOR JSON PATH, INCLUDE_NULL_VALUES;
~~~

The snapshot sqlcmd invocation exited nonzero. The harness raised before writing
`pre_state.json`, and it did not retain that command record's stdout/stderr in
the session file. Therefore the only exact retained failure is:

~~~text
SQL_EXECUTION_VALIDATION: BLOCKED_BY_INFRASTRUCTURE
SANITIZED_FAILURE: JSON snapshot query failed: dbo.FeatureFlags
CLEANUP: PASS
PYTHON_RUNTIME_VALIDATOR_EXIT_CODE: 1
~~~

No more specific cause is claimed. A read-only official sqlcmd documentation
check after cleanup confirmed only that the relevant formatting switches are
documented; it did not recover the missing invocation output or authorize a
retry.

Most importantly, the failure occurred before the first submitted script
invocation. `case_01.sql` was not executed. Cases 02 and 06–12 were not
reached. No first run, second run, expected FK error, expected PK error,
postcondition comparison, or state diff was produced for any submitted script.

Result counts:

~~~text
MATCHED: 0
MISMATCHED: 0
BLOCKED_BY_INFRASTRUCTURE: 9
labels moved to SQLSERVER_VERIFIED: 0
~~~

## 8. Cleanup outputs

The outer `finally` cleanup executed even after the snapshot failure:

~~~text
case_01 synthetic database drop exit: 0
final defensive database drop exit: 0
exact container removal exit: 0
matching container count: 0
exact container absent: true
ProdGuard-named volume count: 0
new volume count: 0
ProdGuard-named network count: 0
new network count: 0
host SQL credential variables present: none
exact generated credential value scan: PASS
managed-memory erasure claimed: false
~~~

Docker held the approved variables transiently in disposable container metadata
until removal. The Env array was never inspected. No second container was
started.

## 9. Documentation-only disposition

Because infrastructure/tooling prevented a valid observation, the phase keeps
only sanitized failure documentation:

- `reviews/03_SQL_EXECUTION_VALIDATION.md`
- `trajectories/build/PHASE_R3_CODEX_SQL_VALIDATION.md`

Transient JSON session files and the unverified runtime harness are excluded
from the commit. No manifest, schema, contract, seed, submitted script,
ground-truth label, README, or authoring-note transition is made.

All nine SQL-backed cases remain `PENDING`. All twelve labels remain
`DRAFT_UNREVIEWED`. Static-only cases 03–05 remain `NOT_REQUIRED`.
`evals/frozen` remains absent.

## 10. Post-attempt validation

The two committed metadata-only entry points were rerun after cleanup:

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\evals\draft\validation\validate_draft.ps1
.\.venv\Scripts\python.exe .\evals\draft\validation\validate_draft.py
~~~

The Windows PowerShell wrapper exited 0 and reported:

~~~text
POWERSHELL_EDITION: Desktop
POWERSHELL_VERSION: 5.1.26100.9278
VALIDATOR_MODE: METADATA_ONLY_NO_SQL_EXECUTION
PYTHON_VERSION: 3.13.7
SQL_EXECUTION_VALIDATION: PENDING
INDEPENDENT_LABEL_REVIEW: INITIAL_AUDIT_COMPLETE_FINAL_REREVIEW_PENDING
DEPENDENCY_VERSION: attrs==25.4.0
DEPENDENCY_VERSION: jsonschema==4.26.0
DEPENDENCY_VERSION: jsonschema-specifications==2025.9.1
DEPENDENCY_VERSION: referencing==0.37.0
DEPENDENCY_VERSION: rpds-py==0.30.0
DEPENDENCY_VERSION: typing-extensions NOT_APPLICABLE_PYTHON_3_13_PLUS
DRAFT_CORPUS_STRUCTURE: PASS
JSON_SCHEMAS: 3 DRAFT7_VALID
JSON_YAML_DOCUMENTS: 25 SCHEMA_VALID
MANIFEST_CASES: 12
TAXONOMY_CELLS: 12 UNIQUE_COMPLETE
CHALLENGING_CASES: 1 case_12
CASE_SCRIPTS: 12 NONEMPTY_TEXT_INVARIANTS_VALID
DEPLOYMENT_CONTRACTS: 12 SCHEMA_VALID
GROUND_TRUTH_LABELS: 12 DRAFT_UNREVIEWED
SEED_FIXTURES: 12 RESET_PREFIX_VALID
EXECUTION_REQUIRED_CASES: 7 PENDING
EXECUTION_CONFIRMATION_CASES: 2 PENDING
STATE_DEPENDENT_CASES: 6 PENDING
STATIC_CLASSIFICATION_CASES: 3 NOT_REQUIRED
SQL_LINE_RANGES: 9 IN_BOUNDS
DISPOSITION_ENUMS: PASS WARN BLOCK SANDBOX_ERROR
NO_LABEL_SQL_SERVER_VERIFIED: PASS
REMEDIATED_AUTHORED_INVARIANTS: PASS_TEXT_ONLY
PRIVACY_CREDENTIAL_PATTERN_SCAN: PASS 53 PAYLOAD_FILES
FROZEN_CORPUS: NOT_CREATED
PYTHON_VALIDATOR_EXIT_CODE: 0
WINDOWS_POWERSHELL_VALIDATOR_EXIT_CODE: 0
~~~

The direct Python validator separately exited 0 with the same metadata summary
from `VALIDATOR_MODE` through `FROZEN_CORPUS`, followed by:

~~~text
DIRECT_PYTHON_VALIDATOR_EXIT_CODE: 0
~~~

A separate pattern scan limited to the two retained R3 Markdown files checked
eight private-path, credential, identifier, email, and non-loopback-address
categories without printing match content:

~~~text
PRIVACY_SCAN_FILES: 2
PRIVACY_SCAN_CATEGORIES: 8
PRIVACY_CREDENTIAL_SCAN: PASS
~~~

Read-only post-cleanup Docker and host-environment checks returned:

~~~text
EXACT_CONTAINER_COUNT: 0
R3_LABELED_CONTAINER_COUNT: 0
PRODGUARD_NAMED_VOLUME_COUNT: 0
PRODGUARD_NAMED_NETWORK_COUNT: 0
HOST_SQL_CREDENTIAL_VARIABLES_PRESENT: none
~~~

Runtime-evidence schema validation, evidence-path validation, and case/hash
cross-checking are `NOT APPLICABLE`: the infrastructure failure occurred before
one complete runtime case record could be retained, and the failed transient
harness/schema were removed. This is a documentation-only blocked disposition,
not a successful runtime-evidence set. Required completeness was not achieved:

~~~text
runtime case records: 0/9
first-run evidence completeness: 0/9
second-run evidence completeness: 0/9
~~~

Before staging, Git reported only the two untracked R3 documentation files;
`evals/draft` matched `HEAD`, and `evals/frozen` did not exist.

~~~text
git diff --name-only: empty (the two retained files were still untracked)
git diff -- evals/frozen: empty
EVALS_FROZEN_EXISTS: False
EVALS_DRAFT_DIFF_EXIT_CODE: 0
UNTRACKED_FILE_COUNT: 2
reviews/03_SQL_EXECUTION_VALIDATION.md
trajectories/build/PHASE_R3_CODEX_SQL_VALIDATION.md
transient runtime harness/schema files: ABSENT
TRANSIENT_RUNTIME_ARTIFACT_FILE_COUNT: 0
~~~

The first staged `git diff --cached --check` exited 2 because the Markdown
headers contained explicit two-space hard breaks. Those spaces were removed;
the staged whitespace check was then rerun as part of the final commit gate.

~~~text
STAGED_DIFF_CHECK_EXIT_CODE: 0
STAGED_EVALS_DRAFT_DIFF_EXIT_CODE: 0
STAGED_EVALS_FROZEN_DIFF_EXIT_CODE: 0
EVALS_FROZEN_EXISTS: False
~~~

## 11. Prohibited-action confirmation

- No submitted SQL script executed.
- No LocalDB or native SQL Server was contacted.
- No employer, client, production, or private database/data was contacted.
- No model API or paid authenticated API call occurred.
- No baseline ran.
- No parser, detector, deterministic product rule, analysis agent, product
  sandbox executor, product verifier, report generator, UI, or other ProdGuard
  product component was created.
- No result score was calculated or claimed.
- No frozen corpus was created.
- No credential value or derivative was logged, persisted, printed, hashed,
  committed, or otherwise retained.

## 12. Remaining blockers and human checkpoint

A new human authorization is required before any second container attempt. The
next attempt must first revise the snapshot path so the complete command record
is persisted before raising, then statically re-review that change. It must
start again from the nine still-`PENDING` labels and must not treat the
successful authentication/setup evidence as SQL execution validation.

Final result: `SQL EXECUTION VALIDATION BLOCKED`.
