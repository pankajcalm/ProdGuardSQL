# ProdGuard SQL — snapshot-harness repair

**Recorded:** 2026-08-30 (America/New_York)

**Phase:** R4A — durable snapshot-harness repair

**Starting commit:** `821e0f765e19e47bbb894b1634aa77a2143faebf`

**Status:** PASS — offline harness and metadata validation only

## R3 root-cause boundary

The retained R3 evidence establishes only the following:

1. SQL Server startup and the single permitted `sa` authentication probe passed.
2. Case 01 database creation, shared-schema installation, seed installation,
   and both declared preconditions passed.
3. The first pre-state snapshot command returned nonzero.
4. The exact stdout, stderr, argv, and client error from that command were not
   retained.
5. No submitted case script ran.
6. The snapshot failure's root cause therefore remains **UNKNOWN**.

No document may attribute the R3 failure to `FOR JSON`, sqlcmd formatting,
Docker, SQL Server, authentication, encoding, query syntax, or output parsing
until a retained command record proves that attribution. R4A repairs evidence
retention and snapshot-protocol robustness; it does not implement or validate
an assumed root-cause fix.

## Scope boundary

This tooling is fixed-corpus evaluation infrastructure only. It is not the
ProdGuard product sandbox executor. R4A has no live execution mode, and another
container has not been authorized. The proposed future use of `sa` applies only
inside one disposable, isolated container holding synthetic corpus data; it is
not production guidance. A future ProdGuard product identity may be explicitly
created with least privilege in a separate, reviewed implementation phase.

The R4A entry points accept no connection string, arbitrary SQL path, or live
mode argument. Only the repository Python interpreter is launched by one
offline test. Docker, sqlcmd, SQL Server, LocalDB, submitted SQL, and external
model APIs were not invoked.

## Files created

- `evals/draft/validation/validate_runtime.py`
- `evals/draft/validation/validate_runtime.ps1`
- `evals/draft/validation/runtime_evidence.schema.json`
- `evals/draft/validation/tests/test_runtime_harness.py`
- `reviews/04_SNAPSHOT_HARNESS_REPAIR.md`
- `trajectories/build/PHASE_R4A_CODEX_HARNESS_REPAIR.md`

No case script, contract, seed, provisional ground-truth label, taxonomy,
severity, disposition, or line range changed. `evals/frozen` was not created.

## Command-capture architecture

The future command design is write-first and uses one fixed abstraction for
future Docker, `docker cp`, `docker exec`, and sqlcmd work:

1. Create a unique `commands/<command_id>/` directory after rejecting linked,
   junction, or reparse-point path components.
2. Materialize any generated snapshot query inside the evidence tree and bind
   it by relative path, purpose, exact text, and SHA-256.
3. Atomically write schema-validated `command.json` before process launch.
4. Open `stdout.txt` and `stderr.txt` before process launch, stream into them,
   and apply exact-value redaction across arbitrary chunk boundaries.
5. Retain launch, wait, timeout, termination, stream, output-finalization, and
   nonzero-exit outcomes. Compound failures preserve lifecycle truth and the
   original sanitized launch/wait exception where one exists; incomplete
   stream capture takes explicit classification priority.
6. Flush, `fsync`, and close output handles, then atomically write an initial
   schema-valid `result.json` before parsing or raising.
7. Parse only a successful capture, atomically replace `result.json` with its
   `FINAL` parser state, and only then return or raise.
8. When loading a complete result, revalidate the JSON Schema and semantic
   invariants, bind the directory to its command ID, reject link components,
   require the companion command and streams, and verify retained byte counts.
9. Accept a future Docker `CommandSpec` only when its argv matches an internally
   fixed factory shape. The snapshot factory binds case, table, generated query
   text/hash, Docker context, container, and exact container `-i` path.

JSON writes use same-directory exclusive temporary files, flush plus `fsync`,
and `os.replace`; incomplete temporary files are never accepted as complete
records. The command schema records only supplied environment-variable names,
not values. The future Docker child environment is an explicit host allowlist
plus the three SQL Server variables. Provider keys, Docker host/context
overrides, and unrelated parent variables do not propagate.

## Fixed-corpus boundary

The harness loads only `evals/draft/manifest.yaml`, requires exactly the nine
`PENDING` cases (`01`, `02`, `06`, `07`, `08`, `09`, `10`, `11`, and `12`),
requires their exact committed case/contract/seed/label/schema paths, and
checks the contract target-table mapping. All fixed corpus inputs are covered
by the normalized SHA-256 integrity digest
`1f5ac1add98afca7594daf2feb80a0316d5e18d9755a3ca105afbe611e1ed3e1`.
Absolute paths, traversal, case-identity drift, manifest drift, content drift,
missing files, and linked/reparse-point ancestors fail closed.

## Snapshot query and parser protocol

Each approved table has a fixed column/type/key catalog. Its generated query:

- starts with `SET NOCOUNT ON`;
- names every column explicitly;
- uses a stable `ORDER BY` over the declared key;
- emits `FOR JSON PATH, INCLUDE_NULL_VALUES`;
- substitutes `[]` for an empty result; and
- wraps the JSON in `__PRODGUARD_JSON_BEGIN__` and
  `__PRODGUARD_JSON_END__` sentinels.

The parser reads the complete retained streams, accepts UTF-8 with an optional
BOM and multiline JSON between exactly one ordered sentinel pair, and rejects
blank output, missing/duplicate/reversed sentinels, surrounding output,
unexpected stderr, invalid encoding, truncated/invalid/duplicate-key JSON,
wrong shape, wrong columns/types, duplicate row keys, or unstable row order.
Canonical state is compact UTF-8 JSON with sorted object keys while preserving
the database row order; metadata and timestamps remain outside the hashed
state payload. Snapshot-state evidence is bound to case, table, capture phase,
query SHA-256, source command ID, source stdout path, ordered columns, and
canonical SHA-256.

## Proposed future SQL/container identity

The builders are inert in R4A. A future separately authorized live phase would
use:

- Docker context: `desktop-linux`
- container: `prodguard-r4-sqlserver-2022`
- image:
  `mcr.microsoft.com/mssql/server@sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89`
- network: `none`; no published port; no host volume
- database: `ProdGuardValidation`
- executable: `/opt/mssql-tools18/bin/sqlcmd`
- identity: `sa`, only for that disposable synthetic container
- password transport: `MSSQL_SA_PASSWORD` into the container and then
  `SQLCMDPASSWORD`; never `-P` and never a persisted value

The exact proposed sqlcmd snapshot option sequence is:

~~~text
-S tcp:127.0.0.1,1433 -U sa -d ProdGuardValidation -C -b -r1 -l 15 -t 30 -h -1 -w 65535 -y 0 -i /tmp/prodguard-r4/queries/<fixed-table-query>.sql
~~~

The preceding executable/arguments are wrapped by fixed `docker --context
desktop-linux exec prodguard-r4-sqlserver-2022 ...` argv. `-W` is deliberately
absent because it is incompatible with `-y`; `-Y` is absent; `-y 0` occurs
exactly once. A future retained `sqlcmd -?` probe must identify the ODBC variant
from content, show the exact `-r[0|1]` domain and every other required option,
and pass the live-evidence gate. Go sqlcmd may be recorded as an observed
variant, but it is refused by this ODBC-specific argv template.

## Complete offline test matrix

| Area | Tests | Covered behavior | Result |
|---|---:|---|---|
| Durable command lifecycle | 16 | write-first success, repository-Python boundary, nonzero, launch failure, empty exception fallbacks, timeout, parser timing, malformed parser result, open/fsync failures, compound launch/timeout/wait-reap plus fsync, and timeout/wait plus stream failures | PASS |
| Sentinel parser | 6 | BOM/multiline success and every required fail-closed sentinel, encoding, JSON, shape, type, key, row-order, stderr, and surrounding-output class | PASS |
| Redaction and atomicity | 12 | linked roots/records, every secret chunk split, whole-tree redaction, argv refusal, automatic secret-env redaction, parser redaction, password forms, interrupted JSON replacement, companion/path/size/mode authorization binding, and non-finite JSON refusal | PASS |
| Canonicalization and queries | 5 | stable hash, invalid shapes/non-finite values, exact table catalog, explicit deterministic SQL, and materialized-query hash binding | PASS |
| Evidence builders | 3 | snapshot-state identity/shape and retained-content sqlcmd identity, exact `-r1` support, and ODBC-only readiness | PASS |
| Future command factories | 6 | environment allowlist, exact sqlcmd argv, isolated/passwordless Docker argv, fixed query staging/`docker cp`, snapshot query/table/context/container/`-i` binding, and offline refusal of every fixed Docker spec with its safe environment | PASS |
| Fixed-corpus boundaries | 7 | nine-case mapping, traversal/absolute/missing paths, pending-set/content/path/table drift, and linked ancestors | PASS |
| Offline entry points | 3 | no-argument contract, live refusal, repository-Python-only child, and ignored live-environment hint | PASS |
| Runtime JSON Schema | 7 | Draft 7 validity, real UTC timestamps, credential/executable restrictions, all offline record shapes, offline/live observation consistency, and runner-emitted records | PASS |
| **Total** | **65** | **No Docker, sqlcmd, SQL, LocalDB, API, or submitted script** | **65 passed** |

## Exact validation results

Final validation used Windows PowerShell 5.1 and the repository `.venv`:

~~~text
POWERSHELL_EDITION: Desktop
POWERSHELL_VERSION: 5.1.26100.9278
RUNTIME_HARNESS_SELF_CHECK: PASS
PENDING_FIXED_CASES: 9
DOCKER_SQL_SQLCMD_API_EXECUTION: NOT_INVOKED
Ran 65 tests
OK
PYTHON_RUNTIME_HARNESS_EXIT_CODE: 0
OFFLINE_RUNTIME_UNIT_TEST_EXIT_CODE: 0
LIVE_SQL_EXECUTION_AFTER_TESTS: NOT_INVOKED
~~~

The existing PowerShell and direct-Python metadata validators both returned
exit code `0`: 12 manifest cases, 12 unique taxonomy cells, one challenging
case, 12 schema-valid `DRAFT_UNREVIEWED` labels, nine execution/confirmation
cases still `PENDING`, privacy scan PASS, and `FROZEN_CORPUS: NOT_CREATED`.
Python AST compilation passed for the harness and tests. Draft 7 schema
self-validation passed. The R4A-artifact privacy/credential-pattern scan passed.

## Security decisions

- Credential values are neither read from host key variables nor retained.
  Fake secrets are generated in memory for tests and exact values are redacted
  from argv, exception text, parser details, stdout, stderr, and JSON records.
- Any environment variable whose name contains password, secret, token, or key
  is automatically included in exact-value redaction.
- The future Docker environment is built from an explicit allowlist and strips
  OpenAI/Anthropic keys and Docker host/context overrides.
- Fixed committed SQL and generated snapshot queries are path- and hash-bound.
- Snapshot interpretation is permitted only after capture is finalized.
- Runtime evidence is JSON-Schema validated plus semantically cross-checked;
  offline records cannot claim live observations.
- The fixed live template gates on retained ODBC sqlcmd evidence; behavior is
  not inferred from the executable filename.

## Unresolved risks and later gates

1. No live command ran, so SQL Server behavior, `FOR JSON`, Docker, sqlcmd
   formatting, and the R3 failure remain unverified. A separately authorized
   SQL execution phase must produce retained evidence before attribution.
2. The future `sqlcmd -?` identity probe and fixed options must pass against the
   actual disposable image before any case begins.
3. OS/process failure combinations were simulated. Atomic rename and file
   flushing reduce partial-evidence risk but cannot make claims about abrupt
   host power loss not tested here.
4. Exact-value redaction cannot discover an unknown secret that is neither in
   an explicitly supplied secret list nor in a recognized secret-named child
   environment variable. The fixed child-environment allowlist limits that
   exposure surface.
5. SQL execution validation, final Claude Code harness/corpus re-review, and the
   qualified-human approval gate remain required before freezing or evaluation.

Another container has not been authorized because this phase expressly limits
work to offline repair and tests. Running one would violate the phase boundary
and would also repeat R3 before the repaired harness receives its required
review.
