# Phase R4E SQL Server Runtime Validation Retry

Date: 2026-08-30 (America/New_York)

Evidence-record window: 2026-08-31T03:33:37.853Z through 2026-08-31T03:33:59.483Z

Command-execution window: 2026-08-31T03:33:37.873Z through 2026-08-31T03:33:59.391Z

Starting branch: `main`

Starting commit: `64bf5b35d4b936b541b7c55021031408d364d5ff`

Fixed corpus commit recorded by the harness: `c263f227f918fb84a4c30f82b7abde7002548465`

Fixed corpus digest: `1f5ac1add98afca7594daf2feb80a0316d5e18d9755a3ca105afbe611e1ed3e1`

## Result

**PHASE_R4E_RESULT: BLOCKED**

**Retained orchestration status:** `BLOCKED` with
`failure_classification=INFRASTRUCTURE_FAILURE` at global step
`06_wait_for_readiness`.

Exactly one authorized live entry-point attempt was made. The reviewed concrete
adapter started exactly one disposable container, but its readiness gate rejected
the retained command result before sqlcmd identity, authentication, database
creation, snapshots, or case execution. The attempt was not retried.

The harness's narrow final report was:

```json
{"adapter_constructed":true,"authorization":{"identity_verified":false,"is_security_credential":false,"status":"PRESENT_MATCHED","variable_name":"PRODGUARD_CORPUS_EXECUTION_APPROVED"},"blocked_step":"06_wait_for_readiness","cases":[],"cleanup_status":"PASS","failure_classification":"INFRASTRUCTURE_FAILURE","residue_status":"PASS","status":"BLOCKED","steps":["01_verify_repository_and_corpus_hashes","02_verify_docker_context","03_verify_pinned_image_digest","04_verify_no_conflicting_container","05_start_one_isolated_container","15_cleanup_in_finally","16_verify_zero_residue"]}
```

No submitted corpus SQL was executed. No case was observed against SQL Server.

## Authorization

The human-authorized, non-secret process checkpoint
`PRODGUARD_CORPUS_EXECUTION_APPROVED=R4D` was present and exactly matched for
the single live call. Retained authorization evidence records:

- `status`: `PRESENT_MATCHED`
- `is_security_credential`: `false`
- `identity_verified`: `false`

The variable was removed from the invoking PowerShell process in `finally`. The
post-run presence check was `False`. It is not treated as identity or as a
credential.

## Environment

| Item | Observed result |
|---|---|
| Docker context | `desktop-linux` |
| Docker CLI version | 28.3.2 |
| Docker Engine version | 28.3.2 |
| Docker Desktop version | 4.44.3 |
| Daemon | Responding |
| Image | `mcr.microsoft.com/mssql/server@sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89` |
| Image availability | Present locally and digest matched |
| Container count started by this attempt | Exactly 1 |
| Container network | `none` |
| Published ports | 0 |
| Mounts | 0 |
| Restart policy | `no` |
| SQL Server version | **NOT OBSERVED** |
| Database collation | **NOT OBSERVED** |
| sqlcmd executable path | **NOT REACHED** |
| sqlcmd variant/version | **NOT REACHED** |
| `-r1` behavior | **NOT OBSERVED** |
| Real HEX snapshot transport | **NOT REACHED** |

The cleanup ownership inspection independently confirmed the pinned image,
fixed container name, `network=none`, empty port bindings, no mounts, restart
policy `no`, and the current run label. Formal `run/isolation.json` was not
written because orchestration stopped before global isolation-recording step 07.

## Readiness failure evidence

Evidence root:

`artifacts/results/r4d-runtime-validation/run-c998a8c44c4c4f39bcda0aaac53e0578`

Readiness command:

- command ID: `cmd-000005-798829e3487d4bda8f2f34be10083a13`
- command record: `commands/cmd-000005-798829e3487d4bda8f2f34be10083a13/command.json`
- result record: `commands/cmd-000005-798829e3487d4bda8f2f34be10083a13/result.json`
- retained/sanitized stdout: `commands/cmd-000005-798829e3487d4bda8f2f34be10083a13/stdout.txt`
- retained/sanitized stderr: `commands/cmd-000005-798829e3487d4bda8f2f34be10083a13/stderr.txt`
- process exit code: 0
- elapsed time: 16,437 ms
- stdout bytes: 0
- stderr bytes: 366
- stderr SHA-256: `dcc1fa4aadfef30397d547dde881436f6ff62612c6c5515a4632ce9786dd5e15`

The sanitized stderr consists of six occurrences of:

```text
grep: /var/opt/mssql/log/errorlog: No such file or directory
```

The committed readiness command loops until the SQL Server ready marker appears
and exits 0 only when `grep -Fq` finds that marker; otherwise it exits 98 after
60 attempts. Therefore, exit 0 is evidence that the marker was eventually
found. Earlier polling attempts nevertheless wrote the missing-file diagnostics
to the retained stderr stream. `ConcreteProductionAdapter._require_success`
requires empty stderr by default, so it rejected this exit-0 readiness result
and orchestration classified the step as `INFRASTRUCTURE_FAILURE`.

This establishes an actual harness-readiness instrumentation defect. It does
not establish SQL connectivity, server identity, version, collation, sqlcmd
identity, or any corpus behavior because orchestration stopped before those
operations.

## Nine-case result matrix

The harness wrote `cases: []`, so it retained zero per-case classifications and
zero per-case runtime-validation records. Because one global infrastructure
gate blocked all case observation, this phase-level matrix derives
`BLOCKED_BY_INFRASTRUCTURE` for each fixed pending case. It does not claim that
any case began execution or that the harness wrote these nine classifications.

| Case | Classification | First-run evidence | Second-run evidence | SQL executed |
|---|---|---|---|---|
| 01 | `BLOCKED_BY_INFRASTRUCTURE` | Not created | Not created | No |
| 02 | `BLOCKED_BY_INFRASTRUCTURE` | Not created | Not created | No |
| 06 | `BLOCKED_BY_INFRASTRUCTURE` | Not created | Not created | No |
| 07 | `BLOCKED_BY_INFRASTRUCTURE` | Not created | Not created | No |
| 08 | `BLOCKED_BY_INFRASTRUCTURE` | Not created | Not created | No |
| 09 | `BLOCKED_BY_INFRASTRUCTURE` | Not created | Not created | No |
| 10 | `BLOCKED_BY_INFRASTRUCTURE` | Not created | Not created | No |
| 11 | `BLOCKED_BY_INFRASTRUCTURE` | Not created | Not created | No |
| 12 | `BLOCKED_BY_INFRASTRUCTURE` | Not created | Not created | No |

Counts:

- `MATCHED`: 0
- `MISMATCHED`: 0
- phase-level derived `BLOCKED_BY_INFRASTRUCTURE`: 9
- retained per-case classifications: 0
- complete first-run case evidence: 0 of 9
- complete second-run case evidence: 0 of 9
- labels moved to `SQLSERVER_VERIFIED`: 0

Cases 03, 04, and 05 remain `NOT_REQUIRED` and were not executed.

## Command and retained-evidence coverage

The concrete adapter methods completed in this order:

1. `verify_repository_and_corpus_hashes` — passed
2. `verify_docker_context` — passed
3. `verify_pinned_image_digest` — passed
4. `verify_no_conflicting_container` — passed
5. `start_one_isolated_container` — passed
6. `wait_for_readiness` — blocked because retained stderr was nonempty
7. `cleanup_owned_container` — passed in `finally`
8. `verify_zero_residue` — passed in `finally`

`record_isolation_metadata` and every later normal-sequence adapter method were
not reached.

The low-level command executor invoked these logical operations in order:

1. `docker-context` — succeeded
2. `image-digest` — succeeded
3. `container-conflict` — succeeded
4. `container-start` — succeeded
5. `container-readiness` — process exit 0, rejected because retained stderr was nonempty
6. `owned-container-list` — cleanup ownership check succeeded
7. `isolation-inspect` — cleanup ownership/isolation check succeeded
8. `container-cleanup` — succeeded
9. `residue-container` — succeeded; empty result
10. `residue-volume` — succeeded; empty result
11. `residue-network` — succeeded; empty result

All 11 command/result pairs and all 22 retained stdout/stderr hashes validated.
Four run-support records and 45 fixed-corpus artifact hashes validated. No
per-case evidence record exists, which is consistent with the pre-case block.

## Mismatches and infrastructure failures

No corpus mismatch was observed because no case executed.

The blocking failure is the readiness instrumentation behavior described above:
transient missing-log diagnostics persisted in stderr, followed by an exit-0
ready-marker result, followed by fail-closed rejection of nonempty stderr.

Two additional deterministic concrete/bundle-validator incompatibilities were
identified during the required full static read but were not reached by this
attempt:

1. `capture_sqlcmd_identity` leaves `query_identity` at its default purpose,
   `SQLCMD-IDENTITY`, while complete-bundle validation requires
   `SQLCMD_IDENTITY`.
2. Concrete command records contain all present allowlisted host environment
   names. On this host that includes `PATH`, `PATHEXT`, `SYSTEMROOT`, `TEMP`,
   `TMP`, `USERPROFILE`, and `WINDIR`, while complete-bundle validation requires
   exactly `PATH`, `SYSTEMROOT`, and `USERPROFILE` for the sqlcmd identity
   command.

These were not causal for the readiness stop. They remain latent fail-closed
evidence-validation blockers for a future attempt and must be reconciled and
tested before another authorized live run.

## Cleanup and residue

Cleanup ran from `finally` and passed:

- the uniquely owned validation container was removed;
- exact fixed validation container count: 0;
- matching R4 container count: 0;
- matching R4 volume count: 0;
- matching R4 network count: 0;
- host process `MSSQL_SA_PASSWORD`: absent;
- host process `MSSQL_PASSWORD`: absent;
- host process `SQLCMDPASSWORD`: absent;
- process authorization token after the wrapper's `finally`: absent.

The independent broad resource counts used these exact read-only filters after
the harness returned:

```text
docker --context desktop-linux ps -a -q --filter name=^/prodguard-r4-sqlserver-2022$
docker --context desktop-linux ps -a -q --filter label=com.prodguard.phase=R4
docker --context desktop-linux volume ls -q --filter label=com.prodguard.phase=R4
docker --context desktop-linux network ls -q --filter label=com.prodguard.phase=R4
```

The retained cleanup and residue records are final, their referenced artifacts
exist, and `zero_validation_residue` is `true`. No managed-memory-erasure claim
is made.

## Post-run validation

| Gate | Result |
|---|---|
| Metadata validator | PASS; exit 0 |
| Runtime harness/schema self-check | PASS; exit 0 |
| Runtime-schema records | PASS; 22 command/result records |
| Evidence-path validation | PASS |
| Retained stream hashes | PASS; 22 |
| Fixed corpus artifact hashes | PASS; 45 |
| Fixed corpus normalized digest | PASS; exact pinned digest |
| Evidence credential/privacy scan | PASS; 48 files; zero high-confidence matches |
| Git evidence byte preservation | PASS; R4 runtime evidence marked `-text` |
| Draft repository privacy scan | PASS; 53 payload files |
| Ground-truth status | 12 of 12 remain `DRAFT_UNREVIEWED` |
| Execution validation | 9 remain `PENDING`; 3 remain `NOT_REQUIRED` |
| Corpus content diff | Empty |
| `evals/frozen` | Absent |
| ProdGuard product implementation | Not created |

## R4D finding status

### R4D-01 — concrete adapter unexercised

**Status: OPEN; partially exercised by live evidence.**

This attempt live-tested concrete Docker context, image, conflict, container
start, readiness, cleanup ownership, isolation inspection, container removal,
and residue operations. It exposed the readiness instrumentation defect. It did
not reach sqlcmd identity, authentication, database setup, HEX snapshots, case
execution, state diffs, second runs, or complete evidence-bundle validation.
The adapter did not complete the nine-case sequence, so R4D-01 is not closed.

### R4D-02 — outer handlers discard exception type

**Status: OPEN.**

Neither of the two outer generic handlers was exercised. The readiness failure
was a classified adapter failure handled through the normal fail-closed path.
R4D-02 therefore remains open for the small post-run diagnostic fix required
before freezing.

## Freeze recommendation

**DO NOT FREEZE.**

The draft corpus remains unverified on SQL Server. Before any new live attempt,
the readiness stderr behavior and the two latent concrete/bundle provenance
incompatibilities need targeted harness remediation plus offline regression
tests. The two R4D P2 findings remain open. A fresh live attempt requires a new,
explicit human authorization checkpoint; this phase's one-attempt authorization
has been consumed.

No OpenAI or other model API, baseline, native SQL Server, LocalDB, production
database, private data source, or ProdGuard product implementation was used.
