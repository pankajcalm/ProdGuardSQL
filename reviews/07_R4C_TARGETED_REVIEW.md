# ProdGuard SQL — targeted review of the R4C runtime-harness remediation

**Recorded:** 2026-08-30 (America/New_York)

**Phase:** R4D — targeted R4C remediation review

**Reviewer disclosure:** Independent-model review substitution — Claude Code.
This is **not** a qualified-human review and **not** a DBA review. It is a
static, offline, independent-model engineering review performed as a
substitution for an independent model reviewer. It does not discharge the
qualified-human execution-approval gate, the independent label review, or any
DBA sign-off on T-SQL semantics. **No statement in this document establishes
live SQL Server behavior.**

The R3 snapshot failure root cause remains **UNKNOWN**. This review does not
attribute it to `FOR JSON`, sqlcmd, parsing, Docker, authentication, encoding,
query syntax, or formatting.

**Result:** `PASS`

---

## Starting-state verification

| Check | Expected | Observed | Result |
|---|---|---|---|
| Branch | `main` | `main` | PASS |
| HEAD | `e40c4a01…` | `e40c4a01cd0541cf7886e9a8910809d150b9938d` | PASS |
| Working tree | clean | clean | PASS |
| Cases changed | none | none | PASS |
| Contracts changed | none | none | PASS |
| Seeds changed | none | none | PASS |
| Ground truth / labels changed | none | none | PASS |
| Labels `DRAFT_UNREVIEWED` | 12 | 12 | PASS |
| `evals/frozen` | absent | absent (`evals/` contains only `draft`) | PASS |
| ProdGuard product implementation | absent | absent | PASS |

## Commit and diff scope

- **Commit reviewed:** `e40c4a01cd0541cf7886e9a8910809d150b9938d` (2026-08-30)
- **Diff reviewed:** `b1dca71b6390d6dcbf677ff17019cdcc97c62abb..e40c4a01cd0541cf7886e9a8910809d150b9938d`
- **Total:** 8 files, 10098 insertions, 120 deletions

Changed files under `evals/draft` (validation harness only — 6 files):

| File | Change |
|---|---|
| `evals/draft/validation/runtime_evidence.schema.json` | +1042 |
| `evals/draft/validation/validate_runtime.py` | +1882 |
| `evals/draft/validation/validate_runtime_live.py` | +3699 (new) |
| `evals/draft/validation/validate_runtime.ps1` | +7 |
| `evals/draft/validation/tests/test_runtime_harness.py` | +1392 |
| `evals/draft/validation/tests/test_runtime_live_orchestration.py` | +938 (new) |

Non-corpus documentation: `reviews/06_CODEX_HARNESS_REMEDIATION.md`,
`trajectories/build/PHASE_R4C_CODEX_HARNESS_REMEDIATION.md`.

**Confirmed:** no case, contract, seed, schema, ground-truth, or label file was
modified. `git diff --name-only` over the range returns only the six validation
files plus the two documentation files.

## Files inspected

- `reviews/05_HARNESS_INDEPENDENT_REVIEW.md`
- `reviews/06_CODEX_HARNESS_REMEDIATION.md`
- `evals/draft/validation/runtime_evidence.schema.json` (2339 lines)
- `evals/draft/validation/validate_runtime.py` (4248 lines)
- `evals/draft/validation/validate_runtime_live.py` (3699 lines)
- `evals/draft/validation/validate_runtime.ps1` (58 lines)
- `evals/draft/validation/tests/test_runtime_harness.py` (2948 lines)
- `evals/draft/validation/tests/test_runtime_live_orchestration.py` (938 lines)
- `evals/draft/validation/validate_draft.py` (unchanged; run for context)
- `evals/draft/ground_truth/case_01.yaml` … `case_12.yaml` (label check only)

## Tests and offline commands run

| Command | Result |
|---|---|
| `git status --short --branch`, `git branch --show-current`, `git rev-parse HEAD` | clean / `main` / `e40c4a0…` |
| `git diff --stat`, `git diff --name-only` over the review range | as tabulated above |
| `python evals/draft/validation/tests/test_runtime_harness.py` | `Ran 88 tests … OK` |
| `python evals/draft/validation/tests/test_runtime_live_orchestration.py` | `Ran 19 tests … OK` |
| `powershell.exe -File evals/draft/validation/validate_runtime.ps1` (PS 5.1.26100.9278, Desktop) | `Ran 107 tests … OK`, `EXITCODE=0` |
| `python evals/draft/validation/validate_runtime.py` | exit `0`, `RUNTIME_HARNESS_SELF_CHECK: PASS`, `PENDING_FIXED_CASES: 9` |
| `python evals/draft/validation/validate_draft.py` | exit `1` — pre-existing environment pin mismatch, see R4D-02 |
| Read-only `python -c` / heredoc probes importing the harness in memory | parser, redaction, authorization, orchestration, schema probes (detailed below) |

**Offline test total: 107/107 passing**, matching the claimed count (88 harness
+ 19 live-orchestration, aggregated by the PowerShell wrapper).

**No Docker, sqlcmd, SQL Server, LocalDB, submitted T-SQL, baseline, or model
API was invoked.** The R4C entry point refuses live execution
(`LIVE_SQL_EXECUTION: REFUSED_REQUIRES_SEPARATE_HUMAN_AUTHORIZATION`), and the
live module was exercised only with in-process fake adapters.

---

# Remediation verdicts

## R4B-01 — Hex transport — **VERIFIED**

Raw JSON line-joining is gone. `validate_runtime.py:1685` (the old
`"".join(wrapped.splitlines())`) no longer exists.

- **SQL side** (`validate_runtime.py:1152-1175`): the query builds
  `@snapshot nvarchar(max)` via `FOR JSON PATH, INCLUDE_NULL_VALUES`, converts
  it to `varbinary(max)` with `CONVERT(varbinary(max), COALESCE(@snapshot, N'[]'))`,
  and emits a single `CONVERT(varchar(max), @payload, 2)` hex envelope between
  `__PRODGUARD_HEX_BEGIN__` / `__PRODGUARD_HEX_END__`.
- **Parser side** (`validate_runtime.py:2424-2542`): exactly one ordered
  sentinel pair is required; non-whitespace surrounding content is rejected;
  only `[ \t\r\n\f\v]` is stripped; any character outside `[0-9A-Fa-f]` plus
  that whitespace class is rejected before decoding; odd length fails closed;
  bytes decode `utf-16-le` with `errors="strict"`; JSON parses with
  `object_pairs_hook=_strict_pairs` (duplicate-key rejection) and
  `parse_constant=_reject_json_constant`. Canonicalization
  (`canonicalize_rows`, `validate_runtime.py:1193-1213`) runs **only after**
  parsing and uses `sort_keys=True` on object keys while preserving list order.

Verified by direct in-memory probe:

~~~text
LF   rows: [{'SettingKey': 'aa', 'SettingValue': 'bb\ncc'}]   hash differs from joined: True
CRLF preserved: True    three distinct canonical hashes (LF / CRLF / collapsed): True
wrapped-hex (7-char lines) canonical hash == unwrapped: True
empty array: []         unicode ('日本語😀') round-trips: True
odd-length hex           -> SNAPSHOT_HEX_ODD_LENGTH
non-hex character        -> SNAPSHOT_HEX_INVALID
duplicate JSON keys      -> SNAPSHOT_JSON_INVALID
truncated JSON           -> SNAPSHOT_JSON_TRUNCATED
corrupt UTF-16LE         -> SNAPSHOT_UTF16LE_INVALID
lone high surrogate      -> SNAPSHOT_UTF16LE_INVALID
missing / duplicate / reversed sentinel -> SNAPSHOT_SENTINEL_{MISSING,AMBIGUOUS,ORDER_INVALID}
surrounding server message -> SNAPSHOT_UNEXPECTED_SURROUNDING_OUTPUT
stderr present           -> SNAPSHOT_STDERR_UNEXPECTED
NaN constant             -> SNAPSHOT_JSON_INVALID
lowercase hex            -> PASS (correctly accepted)
~~~

The required newline test is present and genuine:
`test_hex_transport_preserves_lf_crlf_and_canonical_hashes`
(`tests/test_runtime_harness.py:854-867`) asserts a string containing a real
`\n` (and separately `\r\n`) round-trips intact **and** that its canonical hash
differs from the same string with the break removed.
`test_arbitrary_hex_wrapping_case_unicode_and_empty_array` (`:869-889`) wraps
the payload at every hex position with both LF and CRLF.

**No parser path can silently normalize semantic data.** Whitespace stripping
is confined to the hex alphabet region, which cannot carry semantic content.
No P1 raised.

## R4B-02 — Live orchestration — **VERIFIED**

Live orchestration is genuinely wired, not factory-only.
`ConcreteProductionAdapter` (`validate_runtime_live.py:887-3131`) implements
every `LiveRuntimeAdapter` protocol method against a real
`FixedDockerCommandExecutor`, and `main()` (`:3676-3697`) injects it into
`run_live_orchestration` (`:3410-3674`).

All 27 required checkpoints map onto `GLOBAL_SUCCESS_SEQUENCE` (16 steps,
`:100-117`) and `CASE_SUCCESS_SEQUENCE` (17 substeps, `:119-137`), each gated
by `_require_true` immediately after `_invoke`:

| # | Required checkpoint | Enforced at |
|---:|---|---|
| 1 | corpus/hash verification | `01_verify_repository_and_corpus_hashes` |
| 2 | Docker context | `02_verify_docker_context` |
| 3 | pinned image digest | `03_verify_pinned_image_digest` |
| 4 | conflicting container check | `04_verify_no_conflicting_container` |
| 5 | isolated container start | `05_start_one_isolated_container` |
| 6 | SQL readiness | `06_wait_for_readiness` |
| 7 | isolation inspection | `07_record_isolation_metadata` |
| 8 | sqlcmd identity/help capture | `08_prove_sqlcmd_identity_version_help` |
| 9 | `require_sqlcmd_identity_ready` | `09_require_sqlcmd_identity_ready` |
| 10 | authentication | `10_authenticate` |
| 11 | database recreation | `11_recreate_fixed_synthetic_database` |
| 12 | schema | case substep `b` |
| 13 | seed | case substep `c` |
| 14 | preconditions | case substeps `d`, `e` |
| 15 | pre-state | case substep `f` |
| 16 | retained-evidence validation | case substep `g` |
| 17 | submitted SQL first run | case substep `h` |
| 18 | post-state | case substep `i` |
| 19 | postconditions | case substep `j` |
| 20 | first state diff | case substep `k` |
| 21 | second run | case substep `l` |
| 22–24 | second state / postconditions / diff | case substep `m` |
| 25 | idempotency | case substep `n` |
| 26 | per-case runtime validation record | case substeps `o`, `p` |
| 27 | cleanup | `15_cleanup_in_finally`, `16_verify_zero_residue` |

**Submitted SQL is unreachable if any preceding gate fails.** Verified with a
fake adapter counting `execute_submitted_script` calls, failing each pre-gate in
turn:

~~~text
verify_repository_and_corpus_hashes  BLOCKED CORPUS_INTEGRITY_FAILURE  launches=0
verify_docker_context                BLOCKED INFRASTRUCTURE_FAILURE    launches=0
verify_pinned_image_digest           BLOCKED INFRASTRUCTURE_FAILURE    launches=0
verify_no_conflicting_container      BLOCKED ISOLATION_FAILURE         launches=0
start_one_isolated_container         BLOCKED ISOLATION_FAILURE         launches=0
wait_for_readiness                   BLOCKED INFRASTRUCTURE_FAILURE    launches=0
record_isolation_metadata            BLOCKED ISOLATION_FAILURE         launches=0
verify_sqlcmd_executable             BLOCKED SQLCMD_IDENTITY_FAILURE   launches=0
(malformed identity record)          BLOCKED SQLCMD_IDENTITY_FAILURE   launches=0
authenticate                         BLOCKED AUTHENTICATION_FAILURE    launches=0
recreate_fixed_synthetic_database    BLOCKED DATABASE_RESET_FAILURE    launches=0
recreate_reset_case_state            BLOCKED DATABASE_RESET_FAILURE    launches=0
install_shared_schema                BLOCKED INFRASTRUCTURE_FAILURE    launches=0
install_committed_seed               BLOCKED INFRASTRUCTURE_FAILURE    launches=0
run_every_precondition               BLOCKED PRECONDITION_MISMATCH     launches=0
capture_pre_state                    BLOCKED EVIDENCE_INCOMPLETE       launches=0
validate_retained_preexecution_evidence BLOCKED EVIDENCE_INCOMPLETE    launches=0
verify_submitted_query_hash          BLOCKED QUERY_HASH_MISMATCH       launches=0
=> submitted-script launch count remained 0 in every case
~~~

`test_all_fifteen_preexecution_failures_keep_submitted_callback_zero`
(`tests/test_runtime_live_orchestration.py`) asserts the same property, and
`test_identity_readiness_gate_is_called_once_before_authentication` pins the
step-9-before-step-10 ordering.

**A case failure cannot silently continue with contaminated state.** Verified by
failing `run_every_precondition` only for `case_06`:

~~~text
status=BLOCKED  classification=PRECONDITION_MISMATCH
blocked_step=12.case_06.e_require_preconditions_matched
cases returned: ['case_01', 'case_02']     cases touched: ['case_01','case_02','case_06']
cleanup=1  residue=1  metadata_update=0
~~~

Cases 07–12 were never reached; the exception propagates out of `_run_one_case`
through the `for` loop, and metadata update is suppressed. The happy path with a
faithful identity record yields `PASS`, 9 cases, **exactly 18 submitted-script
launches** (2 per case), cleanup 1, residue 1, metadata 1.
`BLOCKED_BY_INFRASTRUCTURE` and `MISMATCHED` classifications each suppress the
metadata update (verified: `meta=0`).

Cleanup and residue verification run in the outer `finally` (`:3628-3661`),
independently of the failure path, guarded by `start_attempted`, which is set as
the **first statement** of `start_one_isolated_container` (`:1269`) — before any
Docker call — so no container can be created outside cleanup's coverage.
`cleanup_owned_container` (`:2986-3051`) is label-scoped and re-verifies
container identity before `container rm --force`.

Stop gates are connected to the live path. No P1 raised.

## Authorization boundary — **VERIFIED**

`inspect_authorization` (`validate_runtime_live.py:3134-3144`) requires exact
equality with `PRODGUARD_CORPUS_EXECUTION_APPROVED=R4D`
(`AUTHORIZATION_VARIABLE`/`AUTHORIZATION_TOKEN`, `:73-74`), and
`run_live_orchestration` returns `AUTHORIZATION_REQUIRED` **before**
`adapter_factory` is called (`:3423-3435`).

~~~text
absent        -> BLOCKED AUTHORIZATION_REQUIRED  adapter_constructed=False
'r4d'         -> BLOCKED AUTHORIZATION_REQUIRED  adapter_constructed=False
'R4D '        -> BLOCKED AUTHORIZATION_REQUIRED  adapter_constructed=False
''            -> BLOCKED AUTHORIZATION_REQUIRED  adapter_constructed=False
'R4D_EXTRA'   -> BLOCKED AUTHORIZATION_REQUIRED  adapter_constructed=False
'YES'         -> BLOCKED AUTHORIZATION_REQUIRED  adapter_constructed=False
factory invocations across all six: 0
'R4D'         -> factory invoked (adapter construction attempted)
~~~

- **Not treated as a credential:** `AuthorizationRecord.__post_init__`
  (`:176-182`) raises if `is_security_credential` or `identity_verified` is
  true; the value is classified and discarded, never retained or returned.
  `FixedDockerCommandExecutor._validate_docker_argv` (`:496-521`) additionally
  refuses any argv element containing the variable name.
- **No CLI bypass:** `main()` (`:3676-3690`) refuses *every* argument with
  `UNEXPECTED_ARGUMENT` and exit 2 before constructing anything. Verified with
  `--image`, `--container`, `--sql`, `--database`, and a bare case id.
- **No arbitrary image/context/container/database/SQL path:** every field of
  `FixedLiveConfiguration` (`:143-164`) is declared `init=False` with a fixed
  default, so no caller can override any of them. `_validate_docker_argv`
  additionally pins `argv[0] == "docker"` and the
  `("docker","--context",FUTURE_DOCKER_CONTEXT)` prefix.
- **No native/LocalDB connection path exists.** A repository-wide search of
  `evals/draft/validation/*.py` for `localdb`, `pyodbc`, `pymssql`,
  `sqlalchemy`, `Server=`, and `Data Source=` returns no matches. All SQL access
  is `docker exec` → containerised `sqlcmd`.

The SA password never enters argv: it is passed via the `MSSQL_SA_PASSWORD`
environment variable and re-exported inside the container by `_password_wrapper`
(`:1030-1036`), which itself refuses a value shorter than 32 characters.
`_validate_docker_argv` rejects `-P` / `--password` forms outright.

## R4B-03 — Ordering / collation — **VERIFIED**

`_snapshot_rows_issue` (`validate_runtime.py:1117-1145`) computes
`numeric_order_is_portable = all(type_by_column[c] == "integer" for c in key_columns)`
and applies the `current_key < previous_key` monotonic check **only** when that
holds. String-keyed tables (`dbo.ReleaseSettings`, `dbo.AppConfig`) are never
re-sorted or rejected under Python ordinal semantics. Duplicate stable-key
tuples remain rejected (`SNAPSHOT_KEY_DUPLICATE`) for all tables. The fixed
snapshot SQL retains an explicit `ORDER BY` over the bracketed key columns
(`:1166`), and `canonicalize_rows` preserves the database-returned list order
while sorting only keys within each object — so the canonical hash is
order-sensitive.

`test_string_key_order_is_preserved_without_python_collation_emulation`
(`tests/test_runtime_harness.py:1236-1265`) covers punctuation and case
variants (`AB`, `A_B`, `abc`, `ABC`), asserts both the server order and its
reverse parse unchanged, asserts their canonical hashes differ, and asserts
exact duplicates still fail closed.

A completed per-case record retains `database_collation` as a required field.
No claim is made that Python reproduces SQL Server collation.

**Classification: actual SQL Server collation behavior remains
`LIVE_VALIDATION_REQUIRED`** — it is not proven by retained evidence, and this
review does not establish it.

## R4B-04 — stderr policy — **VERIFIED (static policy; live behavior unproven)**

`COMMAND_OUTPUT_POLICIES` (`validate_runtime.py:357-380`) binds each command
class to an explicit `(stdout_requirement, stderr_policy, parser_policy)`
triple:

| Class | stdout | stderr | parser |
|---|---|---|---|
| `SNAPSHOT_HEX_UTF16LE_JSON` | `REQUIRED_NONEMPTY` | `FAIL_CLOSED` | `HEX_UTF16LE_JSON` |
| `SQLCMD_HELP` | `REQUIRED_NONEMPTY` | `DEDICATED_IDENTITY_EVIDENCE` | `SQLCMD_IDENTITY` |
| `SCALAR_RESULT` | `REQUIRED_NONEMPTY` | `FAIL_CLOSED` | `SCALAR` |
| `AUTHENTICATION_SMOKE` | `REQUIRED_NONEMPTY` | `FAIL_CLOSED` | `AUTHENTICATION_SMOKE` |
| `SUBMITTED_SCRIPT` | `OPTIONAL` | `RETAIN_FOR_EXPECTED_SQL_ERROR_COMPARISON` | `EXPECTED_SQL_ERROR_COMPARISON` |
| `TEXT` / `NONE` | `OPTIONAL` | `RETAIN` | `NONE` |

- **Snapshot:** exit 0 required (`failure_classification == "NONE"` implies
  `exit_code == 0`), the hex envelope is required, and any non-blank stderr
  raises `SNAPSHOT_STDERR_UNEXPECTED` (verified by probe).
- **Submitted script:** stderr is retained and routed to
  `build_expected_sql_error_comparison`, never to the snapshot parser. In
  `execute_submitted_script` (`validate_runtime_live.py:2211-2290`) the
  expected-error branch is taken **before** the generic `_require_success`
  check, so a nonzero exit for `case_09`/`case_10` is classified as the expected
  SQL error rather than an infrastructure failure. The comparison record is
  written to `cases/<id>/expected_sql_error_run_<n>.json` **before** the
  `AdapterOperationError` is raised on mismatch, so mismatch evidence is never
  discarded.
- **Pre/postconditions:** `SCALAR_RESULT` policy is explicit — exit 0,
  parseable retained scalar, stderr fail-closed.
- **sqlcmd identity/help:** uses its own `SQLCMD_IDENTITY` parser and record;
  `build_sqlcmd_identity_record` (`validate_runtime.py:2687-2746`) derives the
  variant from retained output content, never from the filename or an assertion.

`-r1` remains intentionally present in `FutureCommandFactory.SQLCMD_SNAPSHOT_OPTIONS`
(`validate_runtime.py:3778-3797`). `_sqlcmd_option_is_listed` (`:2678-2684`)
deliberately requires the documented `-r [0|1]` value domain in retained help
output rather than accepting a bare `-r`. **Its live routing behavior is not
claimed as verified anywhere in the harness or its documentation** — the only
status emitted is `DOCKER_SQL_SQLCMD_API_EXECUTION: NOT_INVOKED`.

**Classification: `-r1` live stdout/stderr routing remains
`LIVE_VALIDATION_REQUIRED`.** Expected submitted-SQL errors cannot be mistaken
for infrastructure failure or discarded. No P1 raised.

## R4B-05 — Zero output — **VERIFIED**

Semantic output requirements exist for all four required-output classes, at
**two independent layers**:

1. **Schema:** `result_record` carries a conditional
   `{"if": record_state=FINAL AND failure_classification=NONE AND
   expected_output_type ∈ {SNAPSHOT_HEX_UTF16LE_JSON, SQLCMD_HELP,
   SCALAR_RESULT, AUTHENTICATION_SMOKE}, "then": stdout_byte_count minimum 1}`.
2. **Semantics:** `_validate_runtime_record_semantics`
   (`validate_runtime.py:688-694`) requires
   `stdout_byte_count > 0` whenever `output_policy.stdout_requirement ==
   "REQUIRED_NONEMPTY"` and `failure_classification == "NONE"`. Missing required
   output finalizes as `OUTPUT_CAPTURE_FAILED` (`:2174`, `:2215`).

**Adversarial construction attempted and refused.** A schema-valid "success"
record (`record_state=FINAL`, `failure_classification=NONE`, `exit_code=0`,
`termination=EXITED`) with `stdout_byte_count=0` was built for each class and
validated against `#/definitions/result_record`:

~~~text
SNAPSHOT_HEX_UTF16LE_JSON  bytes=0 -> INVALID @['stdout_byte_count']: 0 is less than the minimum of 1
SQLCMD_HELP                bytes=0 -> INVALID @['stdout_byte_count']: 0 is less than the minimum of 1
SCALAR_RESULT              bytes=0 -> INVALID @['stdout_byte_count']: 0 is less than the minimum of 1
AUTHENTICATION_SMOKE       bytes=0 -> INVALID @['stdout_byte_count']: 0 is less than the minimum of 1
TEXT / NONE / SUBMITTED_SCRIPT bytes=0 -> pass the stdout rule (correctly optional)
~~~

Submitted DML may have empty stdout only because its state evidence is captured
separately (pre-state, post-state, both diffs, both postcondition sets) and the
per-case record requires all of it.
`test_required_output_classes_reject_zero_stdout_but_optional_classes_allow_it`
covers the same property.

## R4B-06 — Per-case record — **VERIFIED**

`case_runtime_validation_record` requires all 42 fields, covering every item in
the R4D instruction: `case_id`, `corpus_commit`, `corpus_digest`,
`image_digest`, `sql_server_version`, `database_collation`,
`sqlcmd_identity_record`, `authentication_identity_category`,
`script_sha256`/`seed_sha256`/`contract_sha256`/`ground_truth_sha256`,
`precondition_record_paths`, `pre_state_record_paths`,
`first_run_command_record`, `first_post_state_record_paths`,
`first_postcondition_record_paths`, `first_state_diff_record`,
`second_run_command_record`, `second_post_state_record_paths`,
`second_postcondition_record_paths`, `second_state_diff_record`,
`idempotency_result`, `expected_runtime_observations`,
`observed_runtime_observations`, `runtime_classification`,
`supporting_artifact_paths`, `blocking_command_record`,
`blocking_evidence_record`.

Semantic enforcement (`validate_runtime.py:1015-1071`) and bundle
dereferencing (`validate_case_runtime_evidence_bundle`, `:3062-…`) were probed
adversarially against a valid `MATCHED` baseline:

~~~text
MATCHED + evidence_complete=False            -> REJECTED
MATCHED + evidence_mode=OFFLINE_TEST         -> REJECTED
MATCHED + live_sql_server_observation=False  -> REJECTED
MATCHED + observed observations emptied      -> REJECTED
MATCHED + observed != expected               -> REJECTED
MATCHED + idempotency_result flipped         -> REJECTED
MATCHED + wrong corpus_commit                -> REJECTED
MATCHED + wrong corpus_digest                -> REJECTED
MATCHED + wrong script_sha256                -> REJECTED
MATCHED + null first_state_diff_record       -> REJECTED
MATCHED + null second_run_command_record     -> REJECTED
MISMATCHED with no actual mismatch           -> REJECTED
~~~

- **`MATCHED` cannot exist with incomplete required evidence** — requires
  `evidence_mode == LIVE_DISPOSABLE_SQLSERVER`, `live_sql_server_observation is
  True`, `evidence_complete is True`, a non-empty `observed_runtime_observations`,
  and an idempotency result.
- **`MATCHED` cannot exist with failed preconditions** — the bundle validator
  requires `comparison_status == "MATCHED"` for every
  `precondition_record_paths` entry, raising "A required precondition failed"
  otherwise (`:3458-3463`). Postcondition statuses must equal the per-case fixed
  `EXPECTED_MATCHED_POSTCONDITION_STATUS` map.
- **`MATCHED` cannot exist with a failed snapshot** — each condition/snapshot
  companion must have `failure_classification == "NONE"`, `parser_status ==
  "SUCCESS"`, and a replayed parser result equal to the retained one.
- **`MISMATCHED` retains complete mismatch evidence** — requires
  `observed != expected` or a differing idempotency result, so an empty
  `MISMATCHED` is refused.
- **`BLOCKED_BY_INFRASTRUCTURE` identifies a blocking command** — requires
  `evidence_complete is False` plus string `blocking_command_record` and
  `blocking_evidence_record`.
- **Case 07's locked defect** is correctly modelled: `expected_idempotency`
  derives from `"SECOND_RUN_STATE_CHANGE" in expected_observations`, so case 07
  may be `MATCHED` while its idempotency result is `MISMATCHED`.

**Dangling-path and cross-case reference acceptance: not found.**
`_resolve_evidence_reference` (`:2899-2930`) rejects absolute paths, drives,
anchors, `..` components, symlinked/reparse ancestors, post-resolution escapes
from the evidence root, and — critically — non-existent files via
`candidate.is_file()`. Supporting records with a `case_id` that differs from the
bundle's case are rejected ("Supporting evidence belongs to another case",
`:3128-3132`).

## R4B-07 — Redaction — **VERIFIED**

`SecretRedactor.__init__` (`validate_runtime.py:1532-1578`) rejects non-string
values, empty values, and generic values shorter than
`GENERIC_SECRET_MINIMUM_LENGTH` (8). The high-confidence registry accepts only
three explicit credential formats (`sk-…`, `Bearer/Basic …`, `PG(XQZ|YQZ)A7a…`).
Replacements are sorted longest-first (`:1575-1577`).

~~~text
generic ''       -> REJECTED      generic 'a'       -> REJECTED
generic 'abc'    -> REJECTED      generic '1234567' -> REJECTED
generic '12345678' (8-char boundary) -> ACCEPTED
overlap: "x SuperSecretValueExtended y SuperSecretValue z"
      -> "x <REDACTED_CREDENTIAL> y <REDACTED_CREDENTIAL> z"   (longest-first, both erased)
ordinary text "the quick brown fox jumps" -> unchanged
LIVE_SQL_CREDENTIAL_MINIMUM_LENGTH = 32 ; generated SA password length = 49 (>= 32)
~~~

`_generate_sa_password` (`validate_runtime_live.py:989-995`) builds
`"Pg!9aA" + secrets.token_urlsafe(32)` and raises if the result is under 32
characters. `_password_wrapper` re-checks `${#MSSQL_SA_PASSWORD} -ge 32` inside
the container.

Chunk-boundary redaction holds across every split size tested (1, 2, 3, 5, 7,
11, 16, 31, 64, 999 bytes) with overlapping registered secrets — no fragment of
either secret survived, and surrounding ordinary text was preserved.
`StreamingExactRedactor._earliest_match` (`:1628-1653`) explicitly defers a
complete shorter match at a chunk boundary when it could be the prefix of a
longer registered secret.

**No real secret appears in tests or artifacts.** Test secrets are generated
per-run as `"UnitSecret" + uuid4().hex + "A7"`
(`tests/test_runtime_harness.py:82`). No provider API key, live password, or
credential literal was found in the reviewed files.

---

# Test quality assessment

**107/107 offline tests pass** (88 harness + 19 live orchestration), confirmed
independently under Python 3.13.7 directly and under PowerShell 5.1 Desktop via
the wrapper. Count alone was not relied upon; the specific safety properties
were re-derived independently by the in-memory probes recorded above, which
reproduced each claimed behavior without using the test helpers as oracles.

Areas of specific attention:

- **Pre-gate submitted-script launch count** — *not superficial*. The test
  asserts zero launches across fifteen distinct pre-execution failures; my
  independent probe reproduced zero launches across eighteen failure points,
  including a malformed sqlcmd identity record.
- **Case contamination prevention** — *not superficial*. Independently
  reproduced: failing `case_06` leaves cases 07–12 untouched and suppresses the
  metadata update.
- **`finally` cleanup path** — *not superficial*. Cleanup and residue checks are
  in the outer `finally`, run independently of each other (a cleanup failure
  does not skip the residue check), and each records its own status. Verified
  that cleanup runs on failures occurring after container start and is correctly
  skipped when no start was attempted.
- **Evidence persistence before raise** — *not superficial*. The expected-SQL-error
  comparison, residue verification, and durable command records are all written
  before their respective raises; the harness suite carries a dedicated
  `test_nonzero_is_durable_before_raise`,
  `test_timeout_retains_partial_streams_before_raise`, and
  `test_output_fsync_failure_is_finalized_before_raise`.
- **Per-case record completeness** — *not superficial*. Twelve independent
  adversarial mutations of a valid `MATCHED` record were all rejected.
- **Authorization-token refusal** — *not superficial*. Independently reproduced
  across six wrong/absent token forms with zero factory invocations.

One genuine limitation, recorded as R4D-01 below rather than as a defect: the
live-orchestration tests necessarily exercise a fake adapter. They prove the
*sequencing and gating* logic, not the concrete adapter's Docker/sqlcmd
behavior. `ConcreteProductionAdapter`'s ~2200 lines of Docker/sqlcmd interaction
are structurally reviewed but not executed by any test.

---

# Findings

Two findings: **0 P0**, **0 P1**, **2 P2**, **0 P3**. No finding was
manufactured; the great majority of reviewed areas passed cleanly and are
recorded as such above.

## R4D-01 — Concrete live adapter is unexercised by any test

- **Severity:** P2
- **File and lines:** `evals/draft/validation/validate_runtime_live.py:887-3131`
  (`ConcreteProductionAdapter`); test coverage in
  `evals/draft/validation/tests/test_runtime_live_orchestration.py:1-938`
- **Evidence:** All 19 live-orchestration tests inject fake adapters into
  `run_live_orchestration`. Tests that do touch the concrete class exercise only
  narrow static surfaces — `test_configuration_and_concrete_command_scope_are_fixed`,
  `test_low_level_executor_rejects_unpinned_and_credential_argv`,
  `test_exact_authorized_main_wires_concrete_adapter_factory`. No test executes
  `ConcreteProductionAdapter` methods such as `_recreate_database` (`:1491-1585`),
  `_capture_state` (`:1929-2018`), `_run_conditions` (`:1828-1921`), or
  `_run_case11_isolated_probe` (`:2023-2079`). Roughly 2200 lines of the live
  path have no executable coverage, offline or otherwise.
- **Why it matters:** The orchestration *sequence* is proven, but the adapter
  that implements each step is not. A defect inside an adapter method — a
  mis-built argv, a wrong container path, an inverted condition — would not be
  caught by any current test and would first surface during the authorized live
  run, consuming a scarce approved execution window. This is a
  reproducibility/diagnostic risk, not a safety-gate bypass: every adapter
  failure still routes through `AdapterOperationError` → `LiveOrchestrationBlocked`,
  and submitted SQL remains gated.
- **Recommended remediation:** Add offline tests that drive
  `ConcreteProductionAdapter` against a fake `FixedDockerCommandExecutor`
  (injected in place of the real one), asserting the exact argv, container
  paths, staged-file hashes, and record shapes produced by each method. This
  requires no Docker and no live SQL.
- **Must fix before live SQL retry?** No — the safety gates are independently
  proven, and this is a first-attempt-success risk rather than a safety risk.
- **Must fix before freeze?** Yes — a frozen corpus should not depend on
  wholly unexercised execution code.

## R4D-02 — Two outer orchestration handlers discard the exception type

- **Severity:** P2
- **File and lines:** `evals/draft/validation/validate_runtime_live.py:3439`
  (adapter construction) and `evals/draft/validation/validate_runtime_live.py:3624`
  (defensive containment)
- **Evidence:** Both handlers are written `except Exception as exc:` but never
  reference `exc`. Both emit `failure_classification="UNEXPECTED_FAILURE"` with
  `blocked_step` set to a constant (`"adapter_construction"` /
  `"unclassified_orchestration_failure"`), so the exception type is lost. This
  contrasts with `_invoke` (`:3154-3171`), which deliberately preserves it as
  `LiveOrchestrationBlocked(..., type(exc).__name__)`. Confirmed by inspection:
  `awk 'NR>=3436 && NR<=3452' … | grep exc` matches only the `except` line
  itself.
- **Why it matters:** If adapter construction fails during the authorized run —
  for example a permission error creating the evidence root, or a corpus load
  failure — the operator receives only `UNEXPECTED_FAILURE` with no indication
  of what went wrong, and the run is not resumable without re-deriving the cause
  by hand. Since the authorized execution window is scarce, losing the
  diagnostic is materially costly. No safety property is affected: both paths
  fail closed, and the adapter-construction path returns
  `adapter_constructed=False` with `cleanup_status="NOT_REQUIRED"` before any
  container can exist.
- **Recommended remediation:** Include `type(exc).__name__` in the report (as
  `_invoke` already does), or record the redacted exception class in the run
  report's `blocked_step` / a dedicated field. The exception *message* should
  stay out of the report unless passed through `SecretRedactor`.
- **Must fix before live SQL retry?** No — fail-closed behavior is correct; only
  diagnosis is degraded.
- **Must fix before freeze?** Yes — per the P2 definition, a reproducibility and
  diagnostic issue to resolve before freezing.

## Observations that are not findings

- `python evals/draft/validation/validate_draft.py` exits `1` with
  `VALIDATION_ERROR: jsonschema version must be 4.26.0; found 4.25.1` and
  `DRAFT_CORPUS_STRUCTURE: BLOCKED`. This is a **local environment pin
  mismatch**, not an R4C defect: `validate_draft.py` is unchanged in the
  reviewed diff, and the validator's strict pin is behaving as designed. It does
  not affect the runtime harness, whose own validator and all 107 tests pass.
  Recorded here so it is not mistaken for a regression.
- `evals/draft/validation/__pycache__/` exists on disk but is untracked and
  correctly covered by `.gitignore`.

---

# Severity counts

| Severity | Count |
|---|---:|
| **P0** — unsafe for live retry | **0** |
| **P1** — could invalidate evidence or bypass a safety gate | **0** |
| **P2** — reproducibility/diagnostic issue before freezing | **2** |
| **P3** — minor | **0** |

---

# Remaining `LIVE_VALIDATION_REQUIRED` items

None of the following is established by this review or by any retained
evidence. Each requires the separately authorized live run:

1. **Hex envelope survival** through the real pinned sqlcmd/container output
   pipeline (R4B-01) — that `CONVERT(varchar(max), @payload, 2)` reaches the
   host intact under `-h -1 -w 65535 -y 0`.
2. **Live sequencing** — Docker context, pinned image digest, container
   isolation, SQL readiness, cleanup, and zero-residue behavior (R4B-02).
3. **Actual SQL Server collation** and its `ORDER BY` behavior for the
   string-keyed tables in cases 02 and 12 (R4B-03).
4. **`-r1` stdout/stderr routing** in the pinned ODBC sqlcmd client (R4B-04).
5. **sqlcmd identity** — that the container's client is genuinely the ODBC
   variant and lists every option in `SQLCMD_RELEVANT_OPTIONS`, including the
   `-r [0|1]` domain.
6. **Authentication** against the disposable synthetic instance.
7. **Genuine per-case records** — R4C closes representability and static
   reference integrity only; no real `MATCHED` record exists (R4B-06).
8. **The R3 snapshot failure root cause**, which remains **UNKNOWN**.

---

# Final statuses

**R4C_TARGETED_REVIEW:** `PASS`

All seven R4B remediations (R4B-01 through R4B-07) are verified as implemented
and effective against the static, offline evidence available. Both P1 findings
from R4B are closed: the hex transport eliminates the line-joining corruption
class, and the live orchestration is genuinely wired with every stop gate
enforced ahead of submitted SQL. The two P2 findings recorded here concern
diagnostic quality and test coverage of the concrete adapter; neither is a
safety-gate bypass and neither blocks an authorized live retry.

**LIVE_SQL_BEHAVIOR:** `NOT REVIEWED — AUTHORIZED EXECUTION REQUIRED`

**CORPUS_LABEL_STATUS:** `DRAFT_UNREVIEWED`

**FROZEN_CORPUS:** `NOT READY`

**PRODGUARD_IMPLEMENTATION:** `NOT AUTHORIZED`

---

READY FOR AUTHORIZED SQL RETRY
