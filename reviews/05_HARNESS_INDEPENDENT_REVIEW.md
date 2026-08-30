# ProdGuard SQL — independent snapshot-harness review

**Recorded:** 2026-08-30 (America/New_York)

**Phase:** R4B — independent harness review

**Reviewer disclosure:** Independent-model review substitution — Claude Code

**Commit reviewed:** `d010a58b7c470daee8c9d8bb4b05da39bacb359f`

**Branch:** `main` (clean working tree at review start)

**Result:** `NEEDS_REMEDIATION`

## Reviewer qualification statement

This is **not** a qualified-human review and **not** a DBA review. It is a
static, offline, independent-model engineering review performed by Claude Code
as a substitution for an independent model reviewer. It does not discharge the
qualified-human execution-approval gate, the independent label review, or any
DBA sign-off on T-SQL semantics. No statement in this document establishes live
SQL Server behavior.

The R3 snapshot root cause remains **UNKNOWN**. This review does not attribute
it to `FOR JSON`, sqlcmd, parsing, Docker, authentication, encoding, query
syntax, or formatting. Findings below that touch those areas are forward-looking
robustness concerns about the repaired harness, not root-cause claims.

## Starting-state verification

| Check | Expected | Observed | Result |
|---|---|---|---|
| Branch | `main` | `main` | PASS |
| HEAD | `d010a58b…` | `d010a58b7c470daee8c9d8bb4b05da39bacb359f` | PASS |
| Working tree | clean | clean | PASS |
| R4A file count | 6 created | 6 created, 6635 insertions, 0 deletions | PASS |
| Cases/contracts/seeds/labels changed | none | none | PASS |
| Labels `DRAFT_UNREVIEWED` | 12 | 12 | PASS |
| SQL-backed cases `PENDING` | 9 | 9 (`01`, `02`, `06`–`12`) | PASS |
| `NOT_REQUIRED` cases | 3 | 3 (`03`, `04`, `05`) | PASS |
| `evals/frozen` | absent | absent (`evals/` contains only `draft`) | PASS |
| ProdGuard product implementation | absent | absent | PASS |

`git show --stat HEAD` confirms R4A added exactly the six declared files and
modified nothing else.

## Files inspected

- `PRODGUARD_SPEC_V2_FINAL.md`
- `IMPLEMENTATION_HANDOFF.md`
- `docs/AMENDMENT_003_PREFLIGHT_DECOUPLING.md`
- `reviews/03_SQL_EXECUTION_VALIDATION.md`
- `reviews/04_SNAPSHOT_HARNESS_REPAIR.md`
- `trajectories/build/PHASE_R3_CODEX_SQL_VALIDATION.md`
- `trajectories/build/PHASE_R4A_CODEX_HARNESS_REPAIR.md`
- `evals/draft/validation/validate_runtime.py` (2504 lines, complete)
- `evals/draft/validation/validate_runtime.ps1` (57 lines, complete)
- `evals/draft/validation/runtime_evidence.schema.json` (1327 lines)
- `evals/draft/validation/tests/test_runtime_harness.py` (1622 lines, complete)
- `evals/draft/manifest.yaml`
- `evals/draft/fixtures/schema.sql`
- `evals/draft/fixtures/seeds/case_02.sql`, `case_12.sql`
- `evals/draft/cases/case_02.sql`, `case_12.sql`
- `evals/draft/ground_truth/case_01.yaml` … `case_12.yaml`
- `evals/draft/schemas/*.schema.json`

## Offline commands run

- `git status --short --branch`, `git branch --show-current`, `git rev-parse HEAD`,
  `git show --stat --oneline --decorate HEAD`, `git diff -- <draft subtrees>`
- `find`, `ls`, `wc -l`, `grep`, `sed -n` (read-only inspection)
- `python evals/draft/validation/validate_runtime.py` → exit `0`
- `python evals/draft/validation/tests/test_runtime_harness.py` → `Ran 65 tests … OK`
- Read-only `python -c` probes importing the harness to exercise pure parser,
  redaction, catalog, argv-builder, and schema-validation functions in memory

**No Docker, sqlcmd, SQL Server, LocalDB, submitted T-SQL, baseline, or model
API was invoked.** The harness entry point is structurally incapable of
launching Docker or sqlcmd (`OFFLINE_EXECUTABLE_REFUSED`, verified at
`validate_runtime.py:1391-1397`).

---

# Findings

Seven findings: **0 P0**, **2 P1**, **4 P2**, **1 P3**. No finding was
manufactured to produce a nonempty review; several review areas passed cleanly
and are recorded as such in the section reviews below.

---

## R4B-01 — Sentinel payload line-joining silently corrupts string values

- **Severity:** P1
- **File and lines:** `evals/draft/validation/validate_runtime.py:1685`
  (`payload = "".join(wrapped.splitlines()).strip()`); parser context
  `1633-1719`
- **Evidence:** The parser rejoins the sentinel region by deleting every line
  break unconditionally. Verified offline:

  ~~~text
  input : __PRODGUARD_JSON_BEGIN__[{"SettingKey":"aa","SettingValue":"bb\ncc"}]__PRODGUARD_JSON_END__
  result: PASS, rows = [{'SettingKey': 'aa', 'SettingValue': 'bbcc'}]
  ~~~

  A line break falling inside a JSON string value is absorbed into the value.
  The parser reports `PASS`, and `canonical_sha256` is computed over the
  corrupted rows.
- **Why it matters:** Line-joining is load-bearing — it is what allows a payload
  wider than `-w 65535` to be reassembled (verified: a 70 KB single-row payload
  wrapped at 65535 parses correctly). But the same mechanism cannot distinguish
  a width-induced wrap from a break inside a string. Under `-y 0` and `-w 65535`
  the harness cannot prove which occurred. If it occurs, the harness produces a
  confidently wrong state hash rather than failing closed, which is precisely
  the class of error the fail-closed protocol exists to prevent. This could
  admit false state-diff verification for `case_02` and `case_12`, whose
  snapshot values are strings.
- **Recommended remediation:** Make reassembly provable rather than assumed.
  Either (a) have the query emit the payload in a form that cannot legally
  contain a raw newline inside a string and reject any payload whose rejoin
  changes a string value, or (b) record the pre-join line structure in the
  parser details and assert that every join point falls at the declared width
  boundary, or (c) chunk the payload server-side into fixed-width numbered rows
  and reassemble by index. Any of these must be confirmed against live sqlcmd
  output before reliance.
- **Must fix before next SQL attempt?** Yes — the next attempt should retain
  enough structure to prove which wrapping actually occurs.
- **Must fix before frozen corpus?** Yes.

---

## R4B-02 — Live stop-condition sequence and cleanup are unimplemented and unwired

- **Severity:** P1
- **File and lines:** `evals/draft/validation/validate_runtime.py:2436-2481`
  (`offline_self_check`), `2483-2504` (`main`), `1908-1918`
  (`require_sqlcmd_identity_ready`), `2058-2434` (`FutureCommandFactory`)
- **Evidence:** The module contains argv builders and validators but no
  orchestration layer. Grep over the harness returns `0` occurrences for each
  of: docker context verification, image digest verification, container
  isolation verification, SQL authentication check, database recreation, schema
  installation, and seed installation. `require_sqlcmd_identity_ready` — the
  function that enforces the ODBC-variant and option-support gate — has **no
  caller anywhere in the harness**; its only invocations are in two tests
  (`test_runtime_harness.py:983`, `:1017`). There is no cleanup path, no
  per-case sequencer, and no code that stops the run between cases.
- **Why it matters:** Section K requires that a future attempt stop before
  submitted-case execution if any of thirteen conditions fails, and that one
  case's failure not silently continue with contaminated state. None of that
  ordering exists yet. R4A's own review states the builders are inert, so this
  is a scope boundary rather than a defect in delivered code — but the gate it
  is supposed to provide is not yet real. A future live phase that wires these
  builders together without also implementing the stop sequence would repeat R3
  with better command-level evidence but no run-level containment, and
  `require_sqlcmd_identity_ready` could be omitted from the call path entirely
  without any test failing.
- **Recommended remediation:** In the live phase, implement an explicit ordered
  precondition sequence that calls `require_sqlcmd_identity_ready` and each
  environment check before the first case, aborts the whole run (not just the
  case) on any failure, and runs cleanup from an outer `finally` whose success
  is recorded independently of evaluation success. Add tests asserting that the
  sequencer refuses to proceed when each individual gate fails.
- **Must fix before next SQL attempt?** Yes.
- **Must fix before frozen corpus?** Yes.

---

## R4B-03 — Row-order check uses Python ordinal collation, not SQL Server collation

- **Severity:** P2
- **File and lines:** `evals/draft/validation/validate_runtime.py:534-538`
  (`_normalized_key_value`), `540-560` (`_snapshot_rows_issue`), consumed by
  `parse_snapshot_output` at `1707-1711` and `build_snapshot_state_record` at
  `1789-1790`
- **Evidence:** String keys are compared as `(value.casefold(), value)` tuples
  under Python's ordinal ordering. SQL Server's default
  `SQL_Latin1_General_CP1_CI_AS` collation does not order strings that way.
  Verified offline:

  ~~~text
  rows ordered AB, A_B  -> SNAPSHOT_KEY_ORDER_INVALID
  rows ordered A_B, AB  -> accepted
  rows ordered abc, ABC -> SNAPSHOT_KEY_ORDER_INVALID
  ~~~

  SQL Server's `ORDER BY` under a CI_AS collation generally sorts `AB` before
  `A_B` (punctuation weighting) — the opposite of what this comparator accepts.
- **Why it matters:** Two of the nine pending cases snapshot string-keyed
  tables: `case_02` (`dbo.ReleaseSettings`, key `SettingKey`) and `case_12`
  (`dbo.AppConfig`, key `ConfigKey`). A correct server-side `ORDER BY` could be
  rejected as `SNAPSHOT_KEY_ORDER_INVALID`, producing a spurious
  infrastructure block. **This is currently latent, not live:** the committed
  seeds use only `ReleaseChannel`, `FeatureMode`, and `TelemetryMode` — all
  alphanumeric, no punctuation, no case-only collisions — so present data sorts
  identically under both orders. The risk activates if seeds change or if the
  container's collation differs.
- **Recommended remediation:** Either pin and record the database collation at
  creation and document the comparator as matching it, or stop re-deriving
  order client-side for string keys and instead assert only duplicate-freeness,
  treating the server's `ORDER BY` as authoritative. Record the chosen
  collation in the snapshot-state record.
- **Must fix before next SQL attempt?** No — latent under current seeds, and a
  failure would fail closed as a block, not as false verification.
- **Must fix before frozen corpus?** Yes.

---

## R4B-04 — `-r1` routes server messages to stderr, which the parser rejects wholesale

- **Severity:** P2 — **LIVE_VALIDATION_REQUIRED**
- **File and lines:** `evals/draft/validation/validate_runtime.py:2062-2081`
  (`SQLCMD_SNAPSHOT_OPTIONS`, includes `-r1`); parser stderr rejection at
  `1665-1666`
- **Evidence:** The fixed option sequence includes `-r1`, which directs sqlcmd
  to redirect message output to stderr. `parse_snapshot_output` raises
  `SNAPSHOT_STDERR_UNEXPECTED` on *any* non-blank stderr. Verified offline: a
  benign `Msg 5701 … Changed database context.` on stderr fails the entire
  snapshot even when stdout carries a perfectly valid sentinel payload.
- **Why it matters:** Whether SQL Server emits informational messages on this
  path depends on live server behavior that has never been observed —
  `SET NOCOUNT ON` suppresses row counts, but context-change and other
  informational messages are a separate class. If any is emitted, every
  snapshot fails closed and the run blocks. Static inspection cannot decide
  this; it is a genuine unknown, not a proven defect.
- **Recommended remediation:** During the next authorized attempt, retain the
  sqlcmd probe's stderr behavior explicitly before the first case, and decide
  deliberately whether to (a) keep `-r1` and treat only *severity ≥ 11* content
  as fatal, or (b) drop `-r1` so messages stay on stdout where the surrounding-
  output check already governs them. Do not change this based on assumption —
  base it on the retained probe output.
- **Must fix before next SQL attempt?** No — but it must be **observed and
  recorded** during that attempt before any case is evaluated.
- **Must fix before frozen corpus?** Yes.

---

## R4B-05 — Schema admits a "successful" result with zero retained output bytes

- **Severity:** P2
- **File and lines:** `evals/draft/validation/runtime_evidence.schema.json`
  (`definitions.result_record`); semantic checks at
  `evals/draft/validation/validate_runtime.py:424-460`
- **Evidence:** A `RESULT` record with `record_state: FINAL`, `exit_code: 0`,
  `termination: EXITED`, `failure_classification: NONE`,
  `parser_status: NOT_APPLICABLE`, and **both** `stdout_byte_count: 0` and
  `stderr_byte_count: 0` validates cleanly through
  `validate_runtime_record` — schema and semantics both accept it. Confirmed
  offline.
- **Why it matters:** For command classes whose whole purpose is to produce
  output (`SQLCMD_HELP`, `TEXT`), a zero-byte capture that nonetheless reads as
  an unqualified success is exactly the shape of the R3 failure mode: an
  apparently-clean record that carries no evidence. `AtomicJsonStore.load_complete`
  does verify byte counts against the files on disk (`validate_runtime.py:741-751`),
  so this cannot hide a *mismatch* — but it does not require that an
  output-producing command actually produced output.
- **Recommended remediation:** Add a semantic invariant requiring
  `stdout_byte_count > 0` when the companion command's `expected_output_type`
  is `SQLCMD_HELP` or `SNAPSHOT_SENTINEL_JSON` and the result claims
  `failure_classification: NONE`; classify an empty capture as
  `OUTPUT_CAPTURE_FAILED`.
- **Must fix before next SQL attempt?** No.
- **Must fix before frozen corpus?** Yes.

---

## R4B-06 — No per-case runtime-validation record type exists in the evidence schema

- **Severity:** P2
- **File and lines:** `evals/draft/validation/runtime_evidence.schema.json`
  (`oneOf`, four variants)
- **Evidence:** The schema defines exactly four artifact types: `COMMAND`,
  `RESULT`, `SNAPSHOT_STATE`, `SQLCMD_IDENTITY`. There is no record type
  representing a per-case runtime validation outcome — no structure binding a
  case to its pre-state, first-run, second-run, post-state, precondition
  results, postcondition results, and final runtime classification
  (`MATCHED` / `MISMATCHED` / `BLOCKED_BY_INFRASTRUCTURE`).
- **Why it matters:** Section J requires the schema to represent future
  per-case runtime validation. Without a dedicated record, the nine-case
  matrix that `reviews/03` reports would have to be assembled ad hoc from
  loose command records at report time, with no schema-enforced invariant that
  a case's evidence set is complete before it is called verified. That is the
  gap through which a partially-evidenced case could be reported as validated.
- **Recommended remediation:** Add a `CASE_RUNTIME_VALIDATION` record type
  binding case ID, both run outcomes, all snapshot-state hashes by capture
  phase, precondition/postcondition results, and the runtime classification —
  with a semantic invariant that a `MATCHED` classification requires every
  referenced command and snapshot record to exist and be `FINAL`.
- **Must fix before next SQL attempt?** No — the attempt can retain raw command
  evidence and the record can be added before results are claimed.
- **Must fix before frozen corpus?** Yes.

---

## R4B-07 — Redaction accepts arbitrarily short secret values, risking output corruption

- **Severity:** P3
- **File and lines:** `evals/draft/validation/validate_runtime.py:930-937`
  (`SecretRedactor.__init__`, guards only on `if secret:`)
- **Evidence:** Any non-empty string is accepted as a redaction pattern and
  replaced globally across stdout, stderr, argv, exception text, and JSON
  records. Verified offline with a two-character secret:

  ~~~text
  secret "ab" applied to [{"SettingKey":"ab","SettingValue":"tab"}]
  -> [{"SettingKey":"<REDACTED_CREDENTIAL>","SettingValue":"t<REDACTED_CREDENTIAL>"}]
  ~~~

  Legitimate SQL output is silently corrupted, including inside an unrelated
  word.
- **Why it matters:** This is the "accidentally redact legitimate SQL output"
  case named in Section D. It is **P3 rather than higher** because the realistic
  exposure is small: the only secret fed to the redactor in the planned design
  is the generated SA password, and `FutureCommandFactory._PASSWORD_WRAPPER`
  (`validate_runtime.py:2083-2087`) refuses to proceed unless
  `${#MSSQL_SA_PASSWORD} -ge 32`. A 32-character random value colliding with
  synthetic corpus text is not a practical risk. The weakness is the absent
  guard, not a live corruption path.
- **Recommended remediation:** Enforce a minimum length (e.g. 16 characters) on
  values admitted to `SecretRedactor`, and raise rather than silently accepting
  a shorter one. Optionally record a redaction-hit count in the result record so
  unexpected redaction is visible.
- **Must fix before next SQL attempt?** No.
- **Must fix before frozen corpus?** No — recommended but not blocking.

---

# Section reviews

## C. Command-evidence lifecycle — PASS

All thirteen required properties are genuinely enforced. Verified by reading
`DurableCommandRunner.run` (`validate_runtime.py:1246-1615`) and confirming
against tests that inspect real filesystem state.

| # | Requirement | Enforcement | Result |
|---|---|---|---|
| 1 | `command.json` before launch | `1338-1339` writes and validates before the launch block at `1391` | PASS |
| 2 | Streams opened before launch | `1342` `_open_output_files`, before `1391` | PASS |
| 3 | Streamed, not RAM-only | `_pump` `1168-1192` writes and flushes per chunk | PASS |
| 4 | `result.json` before parse/raise | `1548-1550` "Revision 1 is durable before parsing" | PASS |
| 5 | Nonzero cannot discard output | Nonzero flows through the same finalization; test at `281-295` asserts retained bytes | PASS |
| 6 | Launch failure durable | `1358-1387` writes empty streams then a `FINAL` record | PASS |
| 7 | Timeout preserves partial output | `1440-1459` terminate/kill then join pumps; test at `343-365` | PASS |
| 8 | Compound failures preserve original | `1507-1516` preserves an existing `launch_exception`; stream errors take classification priority at `1487-1497` | PASS |
| 9 | Atomic JSON writes | `AtomicJsonStore.atomic_write_bytes` `676-694`: exclusive temp, `fsync`, `os.replace` | PASS |
| 10 | Incomplete temps not accepted | `load_complete` `696-703` restricts to `command.json`/`result.json`; temps are dot-prefixed `.tmp` | PASS |
| 11 | Byte counts verified | `741-751` compares `st_size` to recorded counts | PASS |
| 12 | Directories bound to command ID | `694-700` requires `parent.name == command_id` and grandparent `commands` | PASS |
| 13 | Link/traversal cannot redirect | `_reject_existing_link_components` `221-238` applied at construction, per-directory, and per-file | PASS |

The two-stage result write (revision 1 `CAPTURE_COMPLETE_PARSE_PENDING`, then
`FINAL`) is the correct repair for the R3 evidence loss: output is durable
before any parsing or raising can occur.

## D. Secret handling — PASS, with R4B-07

- API keys cannot reach child processes: `build_future_docker_child_environment`
  (`248-277`) builds from an explicit allowlist and asserts
  `OPENAI_API_KEY`/`ANTHROPIC_API_KEY`/`AUTHORIZATION`/`DOCKER_HOST`/
  `DOCKER_CONTEXT` are absent. Verified: given all five in the parent, the child
  contains only `PATH`, `SYSTEMROOT`, `USERPROFILE`.
- `DOCKER_HOST` / `DOCKER_CONTEXT` overrides are stripped, and context is pinned
  positionally via `docker --context desktop-linux` (`2178-2180`). The harness
  cannot be redirected to another daemon by environment.
- Passwords never appear in argv: `CommandSpec.__post_init__` (`828-841`)
  rejects `-P`, `--password`, and authorization headers; the semantic validator
  repeats this at `362-376`. Verified argv contains no password value.
- `MSSQL_SA_PASSWORD` transport **is** compatible with the fixed allowlist:
  `_fixed_environment_names` (`2098-2120`) permits host-allowlist ∪ SQL names,
  and `container_start_spec` declares exactly
  `ACCEPT_EULA, MSSQL_PID, MSSQL_SA_PASSWORD, PATH, SYSTEMROOT, USERPROFILE`.
- `SQLCMDPASSWORD` **is** derived inside the container, not transmitted in argv:
  `_PASSWORD_WRAPPER` (`2083-2087`) runs `export SQLCMDPASSWORD="$MSSQL_SA_PASSWORD"`
  inside the disposable container's `bash -c`. Retained argv contains the
  wrapper *script text* only — no value.
- Environment records store names only (`environment_variable_names` at `1327`);
  the runner asserts recorded names exactly equal the supplied child environment
  (`1274-1277`), so an undeclared variable cannot be smuggled in.
- Redaction covers stdout, stderr, argv, exception messages, parser details, and
  JSON records; `StreamingExactRedactor` (`1000-1055`) holds back the longest
  possible partial suffix so a secret split across chunks is still caught —
  tested exhaustively at every split index (`654-664`).
- Any variable whose name matches `(^|_)(PASSWORD|SECRET|TOKEN|KEY)(_|$)` is
  auto-added to redaction (`1265-1270`).
- Paths are tokenized to `<REPOSITORY_ROOT>`, `<USERPROFILE>`, `<EVIDENCE_ROOT>`.
- No impossible managed-memory erasure claim is made anywhere; R4A's review
  explicitly declines it.

The one weakness is the absent minimum-length guard (**R4B-07**).

## E. Fixed-corpus containment — PASS

Verified by direct probing:

- No connection-string, SQL-path, case-ID, container, or database parameter is
  accepted anywhere. `main` refuses any argument (`2484-2487`); the PowerShell
  wrapper does the same (`validate_runtime.ps1:10-14`).
- Only `evals/draft/manifest.yaml` is loaded (`FixedCorpusCatalog.load_fixed`
  `2013-2016`), and the harness asserts its own location is fixed (`2013`).
- Exactly the nine `PENDING` cases are selected; the pending set is compared
  against `PENDING_CASE_IDS` (`2029`), and manifest identities/ordinals must
  equal the fixed twelve (`2023-2028`).
- All five artifact paths per case are bound to exact committed relatives
  (`EXPECTED_CASE_ARTIFACTS` `67-79`, enforced `2035-2040`).
- Absolute paths, drives, anchors, and `..` traversal are rejected
  (`resolve_draft_path` `1993-2007`); the resolved path must stay under
  `DRAFT_ROOT`.
- Symlink/junction/reparse-point ancestors are rejected
  (`_reject_linked_ancestors` `1975-1990`), tested at `1330-1346`.
- Content drift fails closed: a normalized SHA-256 over 53 fixed inputs is
  compared to the pinned digest (`2017-2022`). **I independently recomputed the
  digest and it matches** `1f5ac1add98afca7594daf2feb80a0316d5e18d9755a3ca105afbe611e1ed3e1`.
- **Digest coverage is genuine.** The 53 paths cover the manifest, all three
  draft schemas, `fixtures/schema.sql`, and all four artifacts for all **twelve**
  cases — not just the nine pending. Every path in `ALLOWED_COMMITTED_SQL_PATHS`
  is inside the digest set (verified: zero uncovered). A modified case cannot be
  silently evaluated.
- The three `NOT_REQUIRED` cases **cannot** be used as SQL-backed evidence:
  `CASE_SNAPSHOT_TABLES` contains no entry for `case_03`, `case_04`, or
  `case_05`, and `snapshot_command_spec('case_03', …)` raises
  `CorpusBoundaryError`. Verified directly.
- Cross-case table binding is enforced: `snapshot_command_spec('case_01',
  'dbo.AppConfig')` is refused.

## F. Snapshot query generation — PASS, LIVE_VALIDATION_REQUIRED on execution

Reviewed all ten catalog tables (`TABLE_CATALOG` `477-490`) and the generator
(`generate_snapshot_query` `567-589`).

- No `SELECT *` — asserted in the self-check (`2443`) and confirmed by reading
  every generated query.
- Explicit approved columns only, drawn from the frozen catalog.
- Column names match `fixtures/schema.sql` exactly. I cross-checked all ten
  tables against the committed DDL; every column exists with the declared type,
  and every JSON type mapping (`int`→integer, `nvarchar`→string, `bit`→boolean)
  is correct.
- `ORDER BY` uses the declared key, which is the PRIMARY KEY in every case, so
  keys are unique and stable.
- No arbitrary identifier interpolation: `_bracket` (`562-565`) admits only
  `^[A-Za-z_][A-Za-z0-9_]*$`, and `TableDefinition.__post_init__` (`495-506`)
  re-validates every identifier at catalog construction. Table selection is a
  dictionary lookup against a frozen `MappingProxyType`, so there is no
  injection path through table or column selection.
- `SET NOCOUNT ON;` is the first statement.
- `FOR JSON PATH, INCLUDE_NULL_VALUES` is used.
- Empty result becomes `[]` via `COALESCE(@snapshot, N'[]')`.
- Exactly one begin/end sentinel pair, asserted in the self-check (`2444`).

The generated T-SQL is syntactically plausible for SQL Server 2022: assigning a
`FOR JSON` subquery to a declared `nvarchar(max)` and concatenating sentinels is
valid, and `DECLARE`-then-`SELECT` is well-formed batch T-SQL.

**LIVE_VALIDATION_REQUIRED:** static inspection cannot prove how sqlcmd renders
an `nvarchar(max)` column under `-y 0 -w 65535 -h -1`, nor whether the full
payload survives the client without truncation. That is unproven, not failed.

Note: `INCLUDE_NULL_VALUES` combined with the type-checker would reject a `null`
value (`SNAPSHOT_TYPES_INVALID`). This is **not** a finding, because every
snapshot column in `fixtures/schema.sql` is `NOT NULL`, so no null can legally
appear. The combination is defensive, not contradictory.

## G. Snapshot parsing — NEEDS_REMEDIATION (R4B-01), remainder PASS

| Condition | Behavior | Result |
|---|---|---|
| UTF-8 | strict decode | PASS |
| BOM | `utf-8-sig` accepts optional BOM | PASS |
| Multiline output | rejoined (see R4B-01) | PASS with caveat |
| Missing sentinel | `SNAPSHOT_SENTINEL_MISSING` | PASS |
| Duplicate sentinel | `SNAPSHOT_SENTINEL_AMBIGUOUS` | PASS |
| Reversed sentinel | `SNAPSHOT_SENTINEL_ORDER_INVALID` | PASS |
| Surrounding output | `SNAPSHOT_UNEXPECTED_SURROUNDING_OUTPUT` | PASS |
| stderr present | `SNAPSHOT_STDERR_UNEXPECTED` | PASS (see R4B-04) |
| Blank output | `SNAPSHOT_OUTPUT_EMPTY` | PASS |
| Truncated JSON | `SNAPSHOT_JSON_TRUNCATED` | PASS |
| Invalid JSON | `SNAPSHOT_JSON_INVALID` | PASS |
| Duplicate object keys | `_strict_pairs` → `SNAPSHOT_JSON_INVALID` | PASS |
| Unexpected columns | `SNAPSHOT_COLUMNS_INVALID` | PASS |
| Wrong types | `SNAPSHOT_TYPES_INVALID` | PASS |
| Duplicate row keys | `SNAPSHOT_KEY_DUPLICATE` | PASS |
| Unstable row order | `SNAPSHOT_KEY_ORDER_INVALID` | PASS (see R4B-03) |

Additional review points:

- **sqlcmd headers/separators contaminating the sentinel region:** cannot occur
  inside the region — anything outside the sentinels is caught by the
  surrounding-output check, verified with both a leading heading and a trailing
  `(1 row affected)`. `-h -1` additionally suppresses headers.
- **Line wrapping splitting the payload:** handled by rejoining, and verified
  safe for a 70 KB payload wrapped at 65535 — but unsafe for a break inside a
  string value (**R4B-01**).
- **Whitespace handling:** explicit. Leading/trailing whitespace, CRLF, and a
  trailing newline all parse; a whitespace-only payload is `SNAPSHOT_PAYLOAD_EMPTY`.
- **Large-output truncation:** **LIVE_VALIDATION_REQUIRED.** Neither sqlcmd's
  nor the pipe's behavior on a very large single-column row has been observed.
  The harness would surface truncation as `SNAPSHOT_JSON_TRUNCATED` rather than
  accepting it, which is the correct fail-closed direction.
- **`-w 65535` / `-y 0` consistency:** consistent with the rejoin assumption,
  and `-W` is correctly absent (incompatible with `-y`). Whether `-y 0` means
  "unlimited" on the actual image is **LIVE_VALIDATION_REQUIRED**.
- **Parser depends on unproven behavior:** yes — the rejoin model, `-y 0`
  semantics, and `-r1` stderr routing are all assumptions pending live evidence.
  Recorded as unknowns, not defects, except where a wrong assumption yields a
  silent wrong answer (R4B-01).

## H. sqlcmd readiness gate — PASS, with R4B-02 and R4B-04

The proposed option sequence was reviewed argument by argument against the
built argv (verified by construction):

~~~text
docker --context desktop-linux exec prodguard-r4-sqlserver-2022 bash -c <wrapper>
prodguard-sqlcmd /opt/mssql-tools18/bin/sqlcmd
-S tcp:127.0.0.1,1433 -U sa -d ProdGuardValidation -C -b -r1 -l 15 -t 30
-h -1 -w 65535 -y 0 -i /tmp/prodguard-r4/queries/dbo_FeatureFlags.sql
~~~

- **`-P` absent:** confirmed, and structurally prohibited at three layers
  (`CommandSpec` `828-831`, semantic validator `362-376`, self-check `2477`).
- **`-W` not combined with `-y`:** confirmed; `-W` and `-Y` are both absent and
  the self-check asserts it (`2477`). `-y` occurs exactly once with value `0`
  (`2478`).
- **Go sqlcmd rejected:** `require_sqlcmd_identity_ready` (`1908-1918`) demands
  `variant == "ODBC"`. Variant is classified from **retained output content**,
  never the filename (`1875-1888`). Verified: ODBC-marker text → `ODBC`;
  go-sqlcmd text → `GO`; both markers → `UNKNOWN`; neither → `UNKNOWN`. It fails
  closed to `UNKNOWN`, which the gate rejects.
- **Retained help/version evidence required:** the record binds
  `probe_output_sha256` and `probe_output_path` to `commands/<id>/stdout.txt`,
  and the semantic validator enforces that binding (`484-489`).
- **Required options actually supported:** all twelve in
  `SQLCMD_RELEVANT_OPTIONS` must be `true` (`1917`).
- **`-r1` parsing is exact:** `_sqlcmd_option_is_listed` (`1843-1850`) special-
  cases `-r` to demand the documented value domain. Verified: `-r[0|1]` and
  `-r [0|1]` accepted; bare `-r`, `-r 0|1`, and `-r[0]` all rejected. This
  correctly refuses to infer `-r1` support from generic `-r` presence.
- **Option/argv injection prevented:** argv is built from frozen tuples; the
  only variable is the table name, which is dictionary-looked-up and
  filename-normalized (`snapshot_query_filename` `591-593`).
  `command_matches_spec` (`2398-2434`) re-derives the expected argv and requires
  exact equality, so a hand-built `CommandSpec` cannot smuggle options.
- **Container/context/destination fixed:** all pinned as module constants and
  re-asserted in `command_matches_spec`.
- **Cannot be redirected to a host instance:** `-S tcp:127.0.0.1,1433` is
  evaluated *inside* the container, which runs with `--network none`
  (`2192-2193`), so it can only reach that container's own loopback. Combined
  with the pinned `--context`, redirection to a host or native instance is not
  reachable through configuration.

The gate's **logic** is sound; the problem is that nothing calls it
(**R4B-02**), and the `-r1` stderr consequence is unobserved (**R4B-04**).

## I. Offline test quality — all 65 inspected

I enumerated and read all 65 tests across 10 classes and reproduced the suite
independently (`Ran 65 tests … OK`, 10.2 s). The count is honest — 65 distinct
`def test_` methods, no duplicates inflating it, and several use `subTest` to
cover multiple cases within one test.

| Class | Tests | Assessment |
|---|---:|---|
| `DurableCommandTests` | 16 | Strong. `WriteFirstLauncher` inspects real filesystem state *at launch time*, so write-first is behaviorally proven, not asserted from implementation detail. |
| `SnapshotParserTests` | 6 | Good coverage of every fail-closed class; gap noted below. |
| `RedactionAndAtomicityTests` | 12 | Strong. Chunk-split redaction is tested at *every* split index; whole-tree scan asserts no secret survives anywhere under the evidence root. |
| `CanonicalizationAndQueryTests` | 5 | Adequate; asserts exact catalog and deterministic SQL. |
| `EvidenceBuilderTests` | 3 | Good — explicitly tests that variant comes from content, not filename. |
| `FutureCommandFactoryTests` | 6 | Strong; asserts exact argv and that every fixed Docker spec is refused offline. |
| `FixedCorpusBoundaryTests` | 7 | Strong; covers traversal, absolute, drive, missing, drift, and symlinked ancestors. |
| `OfflineEntrypointTests` | 3 | Adequate; verifies live-env hints are ignored. |
| `RuntimeEvidenceSchemaTests` | 7 | Good; covers Draft 7 validity and offline/live consistency. |

**Coverage of the required areas:** success, nonzero exit, launch failure,
timeout, compound failures, stream-write/finalization failures, atomic JSON
failure, parser failures, evidence loading, fixed-corpus drift, query/path
drift, secret redaction, chunk-boundary redaction, environment allowlisting,
sqlcmd variant rejection, Docker factory containment, and canonicalization
stability are **all covered**.

**Weaknesses identified:**

1. **Missing negative case — the R4B-01 defect is invisible to the suite.**
   `test_wrapped_multiline_json_and_bom_parse` (`547-557`) wraps only at
   structural whitespace (`json.dumps(indent=2)`), where rejoining is lossless.
   No test wraps *inside a JSON string value*, which is exactly the case that
   silently corrupts data. This is the clearest instance of a test passing while
   the underlying safety property is broken.
2. **Missing negative case — no test asserts collation-order assumptions**
   (R4B-03) or exercises string keys containing punctuation or case collisions.
3. **Missing negative case — `require_sqlcmd_identity_ready` is never asserted
   to be *called*.** It is tested in isolation, so the suite would remain green
   if a future live path omitted it entirely (R4B-02).
4. **Missing negative case — no test rejects a zero-byte "successful" capture**
   for an output-producing command (R4B-05).
5. **Mock realism.** `FakeProcess` uses `io.BytesIO` for pipes, which never
   blocks or partially reads. Real pipe behavior — backpressure, partial reads,
   a full OS buffer deadlocking a process that outgrows it — is not exercised.
   The threaded pump design is the correct mitigation for that risk, but the
   tests do not prove it under real load. `test_real_child_is_repository_python_only`
   (`263-280`) is the one test using a genuine subprocess, and its payload is
   tiny. **Recommend** one offline test driving a large (≥1 MB) real-subprocess
   payload through the pump.

I found no tests that merely assert implementation details in place of
behavior, and no duplicated tests padding the count.

## J. Evidence-schema consistency — NEEDS_REMEDIATION

Representable: pre-launch command records (`READY_TO_LAUNCH`), successful
results, nonzero SQL results (`PROCESS_EXIT_NONZERO`), timeout
(`PROCESS_TIMEOUT` + `timed_out` + `termination`), launch failure
(`LAUNCH_FAILED` + `launch_exception`), parser failure (`parser_status: FAILED`
with a matched classification), snapshot state, and sqlcmd identity.

**Not representable:** expected-SQL-error results as a distinct semantic class —
an intentionally failing case (e.g. `case_09`'s expected FK violation) is
indistinguishable from an infrastructure failure at the record level, both
being `PROCESS_EXIT_NONZERO`. And per-case runtime validation has no record type
at all (**R4B-06**).

**Cross-field semantic invariants the code does enforce** beyond JSON Schema
(`_validate_runtime_record_semantics` `344-489`) — this is a genuine strength:

- Timestamps must be real, UTC, and `Z`-suffixed (`349-359`).
- `live_execution_observed` must equal (`evidence_mode == LIVE…` AND
  `process_launched`) — offline records cannot claim live observation (`438-444`).
- A launched process cannot have `LAUNCH_FAILED` termination (`446`).
- `classification == NONE` requires exit 0, not timed out, and `EXITED` (`456-460`).
- A `FINAL` nonzero result must not claim parser success (`453-454`).
- `parser_status` and `parser_result` must agree (`461-468`).
- Stdout/stderr paths must be bound to the command ID (`425-427`).
- Snapshot state must match the fixed table catalog, and its row count,
  canonical hash, and query hash are all recomputed and compared (`470-482`).
- On load, result and command records must agree on `evidence_mode`, and a live
  result requires an authorized Docker command (`726-740`).

**State that could appear successful despite incomplete evidence:** the
zero-byte success record (**R4B-05**). Aside from that, the invariants are
tight and I could not construct another false-success record.

## K. Future live-execution stop conditions — NEEDS_REMEDIATION

Of the thirteen required stop conditions, only two have implemented enforcement
logic, and one of those has no caller:

| Stop condition | Implemented? |
|---|---|
| Docker context mismatch | Pinned in argv; no verification step |
| Image digest mismatch | Pinned in argv; no verification step |
| Container isolation mismatch | Pinned in argv (`--network none`, no ports, no volumes); no post-start verification |
| sqlcmd executable missing | No |
| sqlcmd variant not ODBC | Logic exists (`require_sqlcmd_identity_ready`) — **no caller** |
| Required options unsupported | Logic exists — **no caller** |
| SQL authentication failure | No |
| Database recreation failure | No |
| Schema installation failure | No |
| Seed installation failure | No |
| Precondition mismatch | No |
| Pre-state snapshot failure | Would raise `DurableCommandError`; no run-level abort |
| Retained-evidence validation failure | `load_complete` enforces on read; not sequenced as a gate |

"A failure in one case must not silently continue with contaminated state"
**cannot currently be verified** — there is no per-case loop to inspect. Pinning
values in argv is real containment against redirection, but it is not the same
as *verifying observed state before proceeding*.

**Cleanup guarantees, reviewed separately:** there are none in R4A. No container
removal, database drop, or volume/network check exists in the harness. R3's
cleanup ran from an outer `finally` in the R3-era code, which is not present
here. Cleanup must be implemented and, critically, its success must be recorded
independently of evaluation success so that a passing evaluation cannot mask a
failed teardown.

This is consistent with R4A's declared scope (builders are inert), so it is
recorded as **R4B-02** — work that must exist before the next live attempt
rather than a defect in what R4A delivered.

---

# Finding counts

| Severity | Count | IDs |
|---|---:|---|
| **P0** | **0** | — |
| **P1** | **2** | R4B-01, R4B-02 |
| **P2** | **4** | R4B-03, R4B-04, R4B-05, R4B-06 |
| **P3** | **1** | R4B-07 |
| **Total** | **7** | |

Must fix before next SQL attempt: **R4B-01**, **R4B-02** (and R4B-04 must be
*observed and recorded* during that attempt).

Must fix before frozen corpus: R4B-01, R4B-02, R4B-03, R4B-04, R4B-05, R4B-06.

---

# Explicit live-validation unknowns

The following cannot be resolved by static review and are **not** claimed as
defects:

1. **The R3 root cause remains UNKNOWN.** No retained evidence identifies it.
   This review makes no attribution.
2. Whether sqlcmd emits informational messages to stderr under `-r1`, which
   would fail every snapshot (R4B-04).
3. Whether `-y 0` yields untruncated `nvarchar(max)` output on the pinned image.
4. Whether `-w 65535` wrapping ever lands inside a JSON string value in
   practice (the trigger condition for R4B-01).
5. The actual collation of the created `ProdGuardValidation` database and
   therefore the true server-side `ORDER BY` for string keys (R4B-03).
6. Whether `/opt/mssql-tools18/bin/sqlcmd` exists in the pinned image and
   identifies as the ODBC variant.
7. Whether `FOR JSON PATH` output round-trips through the full docker exec →
   pipe → file path without alteration.
8. Real-pipe backpressure behavior for large payloads (mocks use `BytesIO`).

---

# Final statuses

**HARNESS_STATIC_REVIEW:**
NEEDS_REMEDIATION

**LIVE_SQL_BEHAVIOR:**
NOT_REVIEWED — REQUIRES AUTHORIZED EXECUTION

**CORPUS_LABEL_STATUS:**
DRAFT_UNREVIEWED

**FROZEN_CORPUS:**
NOT READY

**PRODGUARD_IMPLEMENTATION:**
NOT AUTHORIZED

READY FOR CODEX R4B REMEDIATION
