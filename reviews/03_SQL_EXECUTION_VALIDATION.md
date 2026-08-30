# ProdGuard SQL — SQL Server execution validation

**Recorded:** 2026-08-30 17:07 EDT
**Phase:** R3 — SQL Server authentication recovery and draft-corpus execution validation
**Commit under validation:** `c263f227f918fb84a4c30f82b7abde7002548465`
**Result:** `BLOCKED_BY_INFRASTRUCTURE`

This is a sanitized failure record. It contains no credential value, reversible
credential derivative, container ID, private machine path, or unrelated local
Docker resource name.

## Executive result

The one authorized disposable-container attempt was consumed. SQL Server
started, the non-`sa` runner probe failed because the pinned image did not
provision the requested startup database or login, and the single permitted
`sa` fallback probe succeeded. Case 01 then reached a freshly recreated
synthetic database, installed the committed shared schema and seed, and passed
both committed preconditions. The first pre-state JSON snapshot command exited
nonzero. The harness stopped before executing `case_01.sql` and removed the
container.

No submitted case script was executed. No case has a valid first- or second-run
observation. All nine SQL-backed cases therefore remain `PENDING`; none is
`SQLSERVER_VERIFIED`.

The retained harness-level failure was:

~~~text
SQL_EXECUTION_VALIDATION: BLOCKED_BY_INFRASTRUCTURE
SANITIZED_FAILURE: JSON snapshot query failed: dbo.FeatureFlags
CLEANUP: PASS
PYTHON_RUNTIME_VALIDATOR_EXIT_CODE: 1
~~~

The failing snapshot invocation's command-level stdout/stderr was held only in
process memory and was not written before the exception. Its exact underlying
sqlcmd error is therefore unavailable. It would be false to assign a more
specific root cause from the retained evidence. The snapshot query and general
credential-free invocation properties are recorded in the phase trajectory;
the exact failed invocation argv is not retained, and neither item replaces the
missing command output.

## Authentication result

| Check | Result | Evidence |
|---|---|---|
| Runner probe | FAIL | Exit 1; ODBC client reported login failure for the synthetic `prodguard_runner` identity. |
| Startup database | Not provisioned | `DB_ID(N'ProdGuardValidation')` check after `sa` fallback returned absent. |
| Startup login | Not provisioned | `SUSER_ID(N'prodguard_runner')` check after `sa` fallback returned absent. |
| Single `sa` fallback | PASS | Exit 0; smoke result 1; SQL Server version and edition returned. |
| Execution identity selected | `SA_FALLBACK` | No subsequent identity fallback or retry occurred. |

The retained runner client message did not expose the server-side Error 18456
reason, so the failure is recorded as `LOGIN_FAILED_REASON_NOT_EXPOSED_BY_CLIENT`.
It is not inferred from an error state.

## SQL Server and container environment

| Property | Observed value |
|---|---|
| Docker context | `desktop-linux` |
| Docker client | `28.3.2` |
| Docker server | `28.3.2` |
| Image | `mcr.microsoft.com/mssql/server@sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89` |
| SQL Server | Microsoft SQL Server 2022 RTM-CU26, 16.0.4265.3 (X64), Linux |
| Edition | Developer Edition (64-bit) |
| Readiness elapsed | 16.710 seconds |
| Network mode | `none` |
| Published port bindings | 0 |
| Mounts | 0 |
| Restart policy | `no` |
| Persistent volume | None |

The two random values were passed only through the `docker run` child-process
environment under the approved environment-variable names. Docker held them
transiently in the disposable container metadata until removal. The Env array
was not inspected. The retained exact-value scan passed and no value or
derivative is present in this report.

## Case 01 gate reached before the failure

| Step | Exit/result |
|---|---|
| Fresh `ProdGuardValidation` recreation | 0 |
| Shared committed schema install | 0 |
| Committed case 01 seed install | 0 |
| `pre_01` expected 1 / actual 1 | PASS, query exit 0 |
| `pre_02` expected 3 / actual 3 | PASS, query exit 0 |
| Pre-state snapshot | Nonzero; exact command output not retained |
| Submitted `case_01.sql` | NOT EXECUTED |
| Second run | NOT EXECUTED |

## Nine-case validation matrix

| Case | First run | Second run | Postconditions/state diff | Runtime classification | Label action |
|---|---|---|---|---|---|
| case_01 | NOT EXECUTED | NOT EXECUTED | Pre-state snapshot collection blocked | `BLOCKED_BY_INFRASTRUCTURE` | Remains `PENDING` |
| case_02 | NOT REACHED | NOT REACHED | No runtime evidence | `BLOCKED_BY_INFRASTRUCTURE` | Remains `PENDING` |
| case_06 | NOT REACHED | NOT REACHED | No runtime evidence | `BLOCKED_BY_INFRASTRUCTURE` | Remains `PENDING` |
| case_07 | NOT REACHED | NOT REACHED | No runtime evidence | `BLOCKED_BY_INFRASTRUCTURE` | Remains `PENDING` |
| case_08 | NOT REACHED | NOT REACHED | No runtime evidence | `BLOCKED_BY_INFRASTRUCTURE` | Remains `PENDING` |
| case_09 | NOT REACHED | NOT REACHED | No runtime evidence; expected FK failure was not exercised | `BLOCKED_BY_INFRASTRUCTURE` | Remains `PENDING` |
| case_10 | NOT REACHED | NOT REACHED | No runtime evidence; expected partial commit was not exercised | `BLOCKED_BY_INFRASTRUCTURE` | Remains `PENDING` |
| case_11 | NOT REACHED | NOT REACHED | No runtime evidence | `BLOCKED_BY_INFRASTRUCTURE` | Remains `PENDING` |
| case_12 | NOT REACHED | NOT REACHED | No runtime evidence | `BLOCKED_BY_INFRASTRUCTURE` | Remains `PENDING` |

Counts: `MATCHED=0`, `MISMATCHED=0`, `BLOCKED_BY_INFRASTRUCTURE=9`.

Evidence completeness: first run `0/9`; second run `0/9`. Zero complete runtime
case records were retained.

## Cleanup

Cleanup ran from the outer `finally` path:

- active synthetic database drop: exit 0;
- final defensive database drop: exit 0;
- exact disposable container removal: exit 0;
- matching container count: 0;
- ProdGuard-named volume count: 0;
- newly created volume count: 0;
- ProdGuard-named network count: 0;
- newly created network count: 0;
- host `MSSQL_SA_PASSWORD`, `MSSQL_PASSWORD`, and `SQLCMDPASSWORD` variables: absent;
- retained exact generated-credential-value scan: PASS;
- managed-memory erasure claim: not made.

## Freeze decision and remaining gate

Freezing is **not permitted**. The corpus remains `DRAFT_UNREVIEWED`, the nine
SQL-backed labels remain `PENDING`, `evals/frozen` does not exist, and a new
human authorization is required before any second SQL Server container attempt.
The snapshot harness must first be corrected so a future attempt retains the
failing command record before raising. A complete nine-case SQL Server
validation and the planned final independent Claude Code review remain open.
