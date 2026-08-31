# Representative trajectory — Codex implementation agent (phase R4G)

The implementation agent's own record of the R4G remediation. Included because
it shows the agent correctly REFUSING to implement an unsafe instruction: asked
to remove the sqlcmd `-h` flag, it reported BLOCKED because the retained
evidence could not prove that safe, rather than guessing. The supervisor then
reversed the direction to the structurally safe fix.

Sanitized of machine-specific paths.

# Phase R4G - Codex offline sqlcmd option remediation trajectory

**Recorded:** 2026-08-31 (America/New_York)

**Phase:** R4G - Stage 045 correction 1 structural remediation

**Required branch:** `main`

**Starting commit:** `a8e92c7582816cc59fd5a4a74173b5cfdbcf8ac0`

**Execution mode:** offline source inspection, implementation, metadata
validation, runtime self-check, fixed-corpus and retained-evidence digest
verification, and fake-only Python tests.

**Final phase result:** `COMPLETE`

## Starting-state gate

The correction began at the required commit. The tracked source was clean; the
previous blocked-stage review and trajectory already existed as the only two
untracked paths:

```text
?? reviews/10_R4G_SQLCMD_OPTION_REMEDIATION.md
?? trajectories/build/PHASE_R4G_CODEX_OFFLINE_REMEDIATION.md
```

Those user-owned records were updated in place. No unrelated worktree change
was overwritten.

## Retained evidence and accepted correction

The retained R4G evidence root is:

`artifacts/results/r4d-runtime-validation/run-82010961ed2c4a91b5efca89187d16db`

The prior blocked verdict was preserved as the correct conclusion for the
earlier unsafe direction. The evidence still proves:

- `cmd-000014` observed ODBC sqlcmd 18.6.0002.1 Linux;
- `cmd-000015` used `-h -1` and `-y 0`, exited 1 with zero stdout,
  and retained
  `Sqlcmd: The -h and the -y 0 options are mutually exclusive.`;
- orchestration stopped at `10_authenticate` with
  `AUTHENTICATION_FAILURE`;
- no corpus SQL executed; and
- cleanup completed with zero retained residue.

The accepted correction reversed the unsafe direction: retain explicit header
suppression and remove the need for unbounded variable-column display width.
No retained R4E/R4G evidence was edited.

## Implementation

### Bounded ordered HEX protocol

`generate_snapshot_query` still uses:

```text
FOR JSON PATH, INCLUDE_NULL_VALUES
JSON -> varbinary(max) bytes -> varchar(max) HEX accumulator
```

The internal complete values remain `MAX`; none is selected for display. The
HEX accumulator is sliced into `varchar(62)` rows in a table variable with a
unique `bigint` `[ChunkOrdinal]`. The query inserts the begin sentinel once,
inserts bounded chunks, inserts the end sentinel once, then executes:

```sql
SELECT [ProtocolRow]
FROM @snapshot_rows
ORDER BY [ChunkOrdinal];
```

There is no `SELECT *`. Both sentinels are their own rows. Offsets start at
zero and advance by 62 HEX characters, so every boundary is even and cannot
split a byte.

The chosen output type is `varchar(62)`:

- 62 HEX characters represent 31 payload bytes;
- 62 is even, preserving byte boundaries;
- the odd 31-byte span makes any missing full chunk produce an odd UTF-16LE
  byte count, while a missing short final chunk truncates JSON;
- 62 is below a conservative 80-column boundary; and
- 62 is more than 1,000 times smaller than retained `-w 65535`.

### One sqlcmd option source

`FutureCommandFactory.SQLCMD_SNAPSHOT_OPTIONS` now ends with:

```text
-h -1 -w 65535
```

It contains no `-y`. The `-P`, `-W`, and `-Y` prohibitions remain.
`FutureCommandFactory.sqlcmd_options(database)` derives the allowed
`ProdGuardValidation` or `master` variant from that tuple.

The future snapshot and submitted-script builders and
`ConcreteProductionAdapter._sqlcmd_argv` all expand the shared method. The
live adapter has no independent option copy.

The offline self-check now asserts bounded even chunking, explicit ordered
output, exactly one `-h -1`, absence of `-y`, and names the observed sqlcmd
`-h` / `-y 0` mutual-exclusion rule.

### Strict parser retained

`parse_snapshot_output` was not modified. It still rejects:

- missing, duplicate, or reversed sentinels;
- non-whitespace outside the envelope;
- characters outside HEX plus transport whitespace;
- blank or odd-length normalized HEX;
- invalid UTF-16LE or strict JSON; and
- invalid fixed-table shape, types, keys, or ordering.

Only transport whitespace between HEX rows is stripped. LF, CRLF, and Unicode
inside the decoded JSON data are not normalized.

## Regression coverage

The existing snapshot fixtures were routed through own-row chunk envelopes
where appropriate. Three focused test methods were added:

1. multi-chunk reconstruction compares the joined decoded bytes exactly with
   the original UTF-16LE JSON bytes and verifies parsed canonical state;
2. every interior even HEX offset for the test payload is exercised with
   bounded rows and produces identical bytes and parsed output; and
3. every individual payload-row omission fails closed.

Existing tests use Python JSON serialization to model the offline SQL JSON
shape; they continue to cover LF, CRLF, Unicode, `[]`, independently missing,
duplicate, or reversed sentinels, invalid HEX, odd-length HEX, and unexpected
prefix/suffix output. Query tests prove the selected column is bounded
`varchar(62)`, the exact loop consumes `DATALENGTH(@payload_hex)`, the
sentinels are own rows, the source projection and chunk projection are
explicit, and output is ordinal-ordered. Option tests compare the live argv
slice exactly with the shared definition for both allowed databases and retain
`-h -1` while prohibiting `-y`.

## Recorded offline gates

### Syntax compilation

Command:

```powershell
.\.venv\Scripts\python.exe -B -m py_compile .\evals\draft\validation\validate_runtime.py .\evals\draft\validation\validate_runtime_live.py .\evals\draft\validation\tests\test_runtime_harness.py .\evals\draft\validation\tests\test_runtime_live_orchestration.py
```

Exit code: 0. The command emitted no output.

### Focused regressions

The harness-focused run exited 0:

```text
...........................
----------------------------------------------------------------------
Ran 27 tests in 1.623s

OK
```

The live option-builder regression exited 0:

```text
.
----------------------------------------------------------------------
Ran 1 test in 0.001s

OK
```

### Full unittest suite

Command:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s .\evals\draft\validation\tests -p 'test_*.py' -v
```

Exit code: 0. The actual footer was:

```text
----------------------------------------------------------------------
Ran 136 tests in 153.143s
OK
```

Actual final test result: **136 tests, OK, exit 0**.

### Runtime harness self-check

Command:

```powershell
.\.venv\Scripts\python.exe -B .\evals\draft\validation\validate_runtime.py
```

Exit code: 0.

```text
RUNTIME_HARNESS_MODE: R4C_OFFLINE_ONLY
LIVE_SQL_EXECUTION: REFUSED_REQUIRES_SEPARATE_HUMAN_AUTHORIZATION
FUTURE_SQL_IDENTITY: SA_DISPOSABLE_SYNTHETIC_CONTAINER_ONLY_NOT_PRODUCTION_GUIDANCE
RUNTIME_HARNESS_SELF_CHECK: PASS
PENDING_FIXED_CASES: 9
DOCKER_SQL_SQLCMD_API_EXECUTION: NOT_INVOKED
```

### Metadata validator

Command:

```powershell
.\.venv\Scripts\python.exe -B .\evals\draft\validation\validate_draft.py
```

Exit code: 0. Recorded output included:

```text
VALIDATOR_MODE: METADATA_ONLY_NO_SQL_EXECUTION
PYTHON_VERSION: 3.13.7
SQL_EXECUTION_VALIDATION: PENDING
DRAFT_CORPUS_STRUCTURE: PASS
JSON_SCHEMAS: 3 DRAFT7_VALID
JSON_YAML_DOCUMENTS: 25 SCHEMA_VALID
MANIFEST_CASES: 12
GROUND_TRUTH_LABELS: 12 DRAFT_UNREVIEWED
EXECUTION_REQUIRED_CASES: 7 PENDING
EXECUTION_CONFIRMATION_CASES: 2 PENDING
NO_LABEL_SQL_SERVER_VERIFIED: PASS
REMEDIATED_AUTHORED_INVARIANTS: PASS_TEXT_ONLY
PRIVACY_CREDENTIAL_PATTERN_SCAN: PASS 53 PAYLOAD_FILES
FROZEN_CORPUS: NOT_CREATED
```

### Fixed-corpus digest

```text
FIXED_CORPUS_NORMALIZED_SHA256=1f5ac1add98afca7594daf2feb80a0316d5e18d9755a3ca105afbe611e1ed3e1
PINNED_FIXED_CORPUS_NORMALIZED_SHA256=1f5ac1add98afca7594daf2feb80a0316d5e18d9755a3ca105afbe611e1ed3e1
FIXED_CORPUS_DIGEST_CHECK=PASS
```

### Retained-evidence immutability

The first correction-session read-only hash attempt exited 1 because this host
PowerShell exposes neither `Convert.ToHexString` nor the newer .NET method. It
produced no repository write. The compatible `BitConverter` implementation
then exited 0:

```text
R4G_EVIDENCE_FILE_COUNT=98
R4G_EVIDENCE_TREE_SHA256=6c72191ff1964779051b4e9a618faf384d94753812941ec8f32b512e7c715e5f
EXPECTED_R4G_EVIDENCE_TREE_SHA256=6c72191ff1964779051b4e9a618faf384d94753812941ec8f32b512e7c715e5f
R4G_EVIDENCE_IMMUTABILITY_CHECK=PASS
```

### Protected scope

The protected-path status command exited 0:

```text
PROTECTED_STATUS_BEGIN
PROTECTED_STATUS_END
EVALS_FROZEN_EXISTS=False
```

The metadata and digest results prove that cases, contracts, fixtures, ground
truth, manifest, and labels stayed unchanged.

## Final worktree audit

`git diff --check` exited 0 and emitted no whitespace defect. Git separately
reported the existing LF-to-CRLF working-copy warning for the four tracked
Python files; it did not change the exit result.

```text
HEAD=a8e92c7582816cc59fd5a4a74173b5cfdbcf8ac0
BRANCH=main
FINAL_STATUS_BEGIN
 M evals/draft/validation/tests/test_runtime_harness.py
 M evals/draft/validation/tests/test_runtime_live_orchestration.py
 M evals/draft/validation/validate_runtime.py
 M evals/draft/validation/validate_runtime_live.py
?? reviews/10_R4G_SQLCMD_OPTION_REMEDIATION.md
?? trajectories/build/PHASE_R4G_CODEX_OFFLINE_REMEDIATION.md
FINAL_STATUS_END
```

These are the exact six intended paths; no protected path or retained evidence
appears in status.

## Prohibited-action ledger

This correction executed no Docker CLI, sqlcmd, SQL Server, LocalDB, corpus
T-SQL, model API, baseline, or product code. It did not create
`evals/frozen`, change cases/contracts/fixtures/ground truth/manifest/labels,
rewrite retained evidence, or run `git add`, `git commit`, push, merge,
reset, amend, stash, or history rewrite.

## Files to commit

Commit exactly these paths:

1. `evals/draft/validation/validate_runtime.py`
2. `evals/draft/validation/validate_runtime_live.py`
3. `evals/draft/validation/tests/test_runtime_harness.py`
4. `evals/draft/validation/tests/test_runtime_live_orchestration.py`
5. `reviews/10_R4G_SQLCMD_OPTION_REMEDIATION.md`
6. `trajectories/build/PHASE_R4G_CODEX_OFFLINE_REMEDIATION.md`

No Git staging or commit command was run.

## Remaining live proof

This offline stage does not prove:

- actual SQL Server compilation/execution of the generated chunk query;
- complete rendering of each `varchar(62)` row by retained ODBC sqlcmd
  without truncation, padding, wrapping, or other formatting;
- a byte-exact live SQL Server -> JSON -> UTF-16LE -> HEX rows -> parser
  round trip; or
- successful live progress through authentication, scalar, server-identity,
  snapshot, submitted-script, isolated-probe, and case execution.

Those observations require a separately authorized live run. The implementation
does not depend on undocumented default header behavior because `-h -1`
remains explicit.

## Result and handoff

`R4G-B01 = REMEDIATED_OFFLINE_PENDING_AUTHORIZED_LIVE_CONFIRMATION`.

The structural incompatibility is remediated offline, the live builder derives
from one shared option source, and the complete 136-test suite is green.

**PHASE_R4G_RESULT: COMPLETE**
