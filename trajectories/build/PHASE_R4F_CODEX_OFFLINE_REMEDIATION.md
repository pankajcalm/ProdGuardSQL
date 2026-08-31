# Phase R4F - Codex offline remediation trajectory

**Recorded:** 2026-08-31 (America/New_York)

**Phase:** R4F - offline readiness and evidence-provenance remediation

**Required branch:** `main`

**Starting commit:** `fef9179bab3bdd77f205ed90f8a77ecf58f289ff`

**Execution mode:** offline inspection, metadata validation, runtime-schema
self-checks, and Python fake/mock-only tests

**Final phase result:** `BLOCKED`

## Exact instruction received

The complete implementation instruction is preserved below; dash glyphs are
normalized to ASCII for repository portability.

~~~text
# Stage 010 - Complete and commit the R4F offline remediation

You are the implementation agent for ProdGuard SQL. A local supervisor will
independently verify everything you claim. Do not overstate results.

## Situation

An earlier R4F run in this repository was interrupted. Its work is present but
UNCOMMITTED at `HEAD = fef9179bab3bdd77f205ed90f8a77ecf58f289ff` on branch
`main`:

Modified:
- `evals/draft/validation/runtime_evidence.schema.json`
- `evals/draft/validation/tests/test_runtime_harness.py`
- `evals/draft/validation/tests/test_runtime_live_orchestration.py`
- `evals/draft/validation/validate_runtime.py`
- `evals/draft/validation/validate_runtime_live.py`

Untracked:
- `reviews/09_R4F_REMEDIATION.md`

The supervisor has already independently confirmed, before handing you this
task:

- the full suite runs `Ran 131 tests ... OK`, exit 0 (R4E baseline was 107);
- `git status` over `evals/draft/cases`, `contracts`, `ground_truth`, `fixtures`,
  and `manifest.yaml` is EMPTY, i.e. the corpus is untouched;
- 12/12 ground-truth labels remain `DRAFT_UNREVIEWED`;
- the nine SQL cases remain `PENDING`;
- `evals/frozen` does not exist;
- no ProdGuard product implementation exists.

Your job is to FINISH this work, not to redo it. Do not rewrite the existing
remediation wholesale. Change existing code only where you find an actual defect
and can state the evidence for it.

## Authoritative blocker definitions

These come from committed evidence in
`reviews/08_SQL_SERVER_RUNTIME_VALIDATION_RETRY.md`. Do not invent alternatives.

- **R4E-B01** - Readiness polling false failure. The readiness command exited 0
  (the ready marker was found), but six earlier `grep: /var/opt/mssql/log/errorlog:
  No such file or directory` diagnostics remained in the single accumulated
  stderr stream (366 bytes). `_require_success` requires empty stderr, so the
  exit-0 result was rejected and the step was classified
  `INFRASTRUCTURE_FAILURE` at `06_wait_for_readiness`.

- **R4E-B02** - `capture_sqlcmd_identity` leaves `query_identity` at its default
  purpose `SQLCMD-IDENTITY` (hyphen), while complete-bundle validation requires
  `SQLCMD_IDENTITY` (underscore).

- **R4E-B03** - Concrete command records truthfully retain all present
  allowlisted host environment NAMES - on this host `PATH`, `PATHEXT`,
  `SYSTEMROOT`, `TEMP`, `TMP`, `USERPROFILE`, `WINDIR` - while complete-bundle
  validation required exactly `PATH`, `SYSTEMROOT`, `USERPROFILE` for the sqlcmd
  identity command.

- **R4D-02** - The two outer generic exception handlers bind the exception but
  discard its type and message; `LiveRunReport` has no field retaining a safe
  diagnostic.

- **R4D-01** - remains `LIVE_VALIDATION_REQUIRED`. It CANNOT be closed offline.
  Do not claim otherwise.

## Required readiness semantics

Do not broadly whitelist or suppress stderr. The single fixed predicate per
attempt must be logically equal to:

```sh
test -f /var/opt/mssql/log/errorlog && grep -Fq 'SQL Server is now ready for client connections' /var/opt/mssql/log/errorlog
```

Fixed interpretation:

- exit 1 + empty stderr  -> `NOT_READY`
- exit 0 + empty stderr  -> `READY`
- unexpected stderr      -> `INFRASTRUCTURE_FAILURE`
- unexpected exit        -> `INFRASTRUCTURE_FAILURE`
- exhaustion             -> `READINESS_TIMEOUT`

Polling evidence must be persisted per attempt.

## Evidence-provenance principles

- Keep raw execution bytes, canonical parsed content, and normalized repository
  text as distinct hash domains. Never conflate their hashes.
- Do not rewrite runtime evidence merely to agree with Git normalization.
- Paths must not escape the evidence/repository root.
- Git line-ending rules must not silently invalidate claimed raw hashes. Inspect
  `.gitattributes` where it participates.
- Preserve truthful recorded environment NAMES. Never record VALUES.

## Hard prohibitions for this stage

This stage is OFFLINE ONLY. You must not:

- run Docker, `docker` in any form, sqlcmd, SQL Server, or LocalDB;
- execute any submitted corpus T-SQL;
- call any model API;
- modify anything under `evals/draft/cases`, `contracts`, `fixtures`,
  `ground_truth`, or `manifest.yaml`;
- change any ground-truth label or execution-validation status;
- create `evals/frozen`;
- implement any ProdGuard product/detector code;
- push, merge, force-push, rewrite history, or reset;
- log or commit any secret value.

## Tasks

1. Read `reviews/08_SQL_SERVER_RUNTIME_VALIDATION_RETRY.md`,
   `trajectories/build/PHASE_R4E_CODEX_SQL_RETRY.md`, and the untracked
   `reviews/09_R4F_REMEDIATION.md`.

2. Audit the existing uncommitted diff against the five findings above. For each
   of R4E-B01, R4E-B02, R4E-B03, and R4D-02, confirm the fix is actually present
   and correct in the code, and cite the file and line range. If you find a real
   defect or gap, fix it minimally and say exactly what you changed and why.

3. Verify the readiness semantics table is implemented exactly as specified, and
   that no code path broadly ignores or whitelists stderr.

4. Confirm `reviews/09_R4F_REMEDIATION.md` accurately describes the code as it
   now stands. Correct any statement that the code does not support. It must not
   claim R4D-01 is closed.

5. Write the MISSING trajectory file
   `trajectories/build/PHASE_R4F_CODEX_OFFLINE_REMEDIATION.md`, following the
   structure of `trajectories/build/PHASE_R4E_CODEX_SQL_RETRY.md`. It must record
   REAL command invocations and REAL output you actually ran in this session -
   full test-suite output with its final count, the metadata validator, the
   runtime schema self-check, and the corpus digest check. Do not fabricate,
   round, or copy numbers from a previous phase.

6. Run and record, at minimum:
   - the full suite:
     `.venv\Scripts\python.exe -B -m unittest discover -s .\evals\draft\validation\tests -p 'test_*.py' -v`
   - the metadata validator
   - the runtime schema / harness self-check
   - the fixed-corpus digest check
   - `git status --porcelain` over the corpus paths, proving it is empty

7. Confirm and state explicitly in the trajectory:
   - the exact final test count and result;
   - 12/12 labels remain `DRAFT_UNREVIEWED`;
   - nine SQL cases remain `PENDING`;
   - `evals/frozen` absent;
   - no product implementation;
   - no Docker/sqlcmd/SQL/model API executed in this phase;
   - `R4D-01 = LIVE_VALIDATION_REQUIRED` (still open).

8. Stage and commit ONLY the five modified files, `reviews/09_R4F_REMEDIATION.md`,
   and the new trajectory file, with exactly this commit subject:

   ```
   test(eval): fix readiness polling and evidence provenance
   ```

   Do not commit anything else. Do not push.

## Final response

End with a short plain-text summary containing:

- `STAGE_010_RESULT:` `COMPLETE` or `BLOCKED`
- the commit SHA you created
- the exact final test count and result
- one line per finding: `R4E-B01`, `R4E-B02`, `R4E-B03`, `R4D-02`, `R4D-01`
- anything you changed beyond the inherited work, with your reason
- any concern the supervisor should examine

If you cannot satisfy a requirement, report `BLOCKED` with the precise reason.
Do not claim success you cannot evidence.
~~~

## Starting-state gate

The starting state was inspected before any session edit.

```powershell
git rev-parse HEAD
```

```text
fef9179bab3bdd77f205ed90f8a77ecf58f289ff
```

```powershell
git branch --show-current
```

```text
main
```

```powershell
git status --short
```

```text
 M evals/draft/validation/runtime_evidence.schema.json
 M evals/draft/validation/tests/test_runtime_harness.py
 M evals/draft/validation/tests/test_runtime_live_orchestration.py
 M evals/draft/validation/validate_runtime.py
 M evals/draft/validation/validate_runtime_live.py
?? reviews/09_R4F_REMEDIATION.md
```

Git also emitted two warnings that the process could not read
`C:\Users\panka/.config/git/ignore`; those warnings did not add porcelain
records. The branch, HEAD, and inherited dirty set matched the handoff exactly.
No clean, reset, stash, checkout, amend, merge, or history rewrite was used.

## Mandatory reads and inherited-diff audit

The following were read completely before finishing the remediation:

- `reviews/08_SQL_SERVER_RUNTIME_VALIDATION_RETRY.md`
- `trajectories/build/PHASE_R4E_CODEX_SQL_RETRY.md`
- `reviews/09_R4F_REMEDIATION.md`

The five inherited source/test diffs were inspected against both the starting
commit and the current worktree. No code defect was found, so none of those five
files was changed beyond the inherited work during this completion session.

### R4E-B01 - fixed offline

- The exact fixed predicate and polling constants are at
  `evals/draft/validation/validate_runtime.py` lines 4129-4137; fixed argv is at
  lines 4169-4177.
- Python-owned polling and per-attempt persistence are at
  `evals/draft/validation/validate_runtime_live.py` lines 1461-1510; terminal
  ready/failure/timeout behavior is at lines 1512-1533; the exact interpretation
  table is at lines 1537-1564; final summary persistence and cross-record
  validation are at lines 1566-1603.
- Record semantics are enforced at `validate_runtime.py` lines 759-827 and the
  complete path/command/raw-stream/sequence bundle at lines 3215-3376.
- Regression coverage is at `test_runtime_harness.py` lines 1487-1510 and
  `test_runtime_live_orchestration.py` lines 652-866.

### R4E-B02 - fixed offline

- `capture_sqlcmd_identity` explicitly passes
  `_query_none("SQLCMD_IDENTITY")` at
  `evals/draft/validation/validate_runtime_live.py` lines 1708-1721.
- Complete-bundle validation still requires that exact underscore purpose at
  `evals/draft/validation/validate_runtime.py` lines 3495-3548.
- The concrete fake-process regression is at
  `test_runtime_live_orchestration.py` lines 868-910.

### R4E-B03 - fixed offline

- The seven-name host allowlist remains fixed at
  `evals/draft/validation/validate_runtime.py` lines 237-245.
- The producer builds the stripped child environment from required base names
  plus every present nonempty allowlisted host name at lines 454-486. The live
  executor persists only sorted names, never values, at
  `evals/draft/validation/validate_runtime_live.py` lines 719-765.
- Canonical validation requires sorted unique names, all required base names,
  only allowlist members, and no SQL Server environment names without comparing
  to the replay host at `validate_runtime.py` lines 3180-3212. Identity-bundle
  validation applies that rule at lines 3520-3523.
- Mutation and concrete-record regressions are at `test_runtime_harness.py`
  lines 2733-2764 and `test_runtime_live_orchestration.py` lines 868-910.

### R4D-02 - closed offline

- The immutable safe diagnostic and optional `LiveRunReport` field are at
  `evals/draft/validation/validate_runtime_live.py` lines 209-280.
- Exception-type extraction, bounded message sanitization, exact-value
  redaction, and fixed fail-closed fallbacks are at lines 419-534; the concrete
  adapter exact-value redactor is exposed at lines 1320-1323.
- Chained callback causes are retained at lines 3440-3461; adapter-construction
  exceptions at lines 3727-3746; orchestration, cleanup, and residue primary
  diagnostics at lines 3932-3993.
- Regressions are at `test_runtime_live_orchestration.py` lines 367-537.

The report retains one primary diagnostic. Cleanup or residue exceptions fill
it only when no earlier failure classification exists; they do not overwrite an
earlier diagnostic. This qualification was added to the R4F review.

### R4D-01 - still open

`R4D-01 = LIVE_VALIDATION_REQUIRED`. No offline or mocked result in this phase
closes or partially closes the missing full concrete live execution.

## Exact readiness semantics

The only readiness predicate emitted per attempt is:

```sh
test -f /var/opt/mssql/log/errorlog && grep -Fq 'SQL Server is now ready for client connections' /var/opt/mssql/log/errorlog
```

| Retained process result | Readiness interpretation | Orchestration result |
|---|---|---|
| exit 1, empty stderr | `NOT_READY` | continue polling |
| exit 0, empty stderr | `READY` | return success |
| any retained stderr byte | `FAILURE` | `INFRASTRUCTURE_FAILURE` |
| unexpected exit or non-clean process state | `FAILURE` | `INFRASTRUCTURE_FAILURE` |
| 60 clean `NOT_READY` attempts | terminal summary | `READINESS_TIMEOUT` |

Stdout is retained and hashed but does not change this fixed exit/stderr table.
Every attempt has its own command, result, and `READINESS_ATTEMPT` records, and
the terminal `READINESS_RESULT` references the ordered set.

The readiness interpretation does not redirect, discard, suppress,
pattern-match, or whitelist retained stderr: any retained stderr byte fails. It
does not call `_require_success`. The one scoped `require_clean_stderr=False`
elsewhere in the file is only for the separate sqlcmd-help identity probe at
`validate_runtime_live.py` lines 1722-1727.

## Evidence provenance and path policy

The audit kept three hash domains distinct:

1. retained stdout/stderr hashes use the exact retained stream bytes after the
   fixed credential-redaction boundary, never corpus newline normalization;
2. snapshot canonical JSON hashes use parsed canonical row content;
3. the fixed-corpus digest alone applies the repository's deliberate CRLF-to-LF
   normalization over the locked corpus path/content frames.

The readiness bundle recomputes exact retained stream lengths and SHA-256 values
at `validate_runtime.py` lines 3288-3317. Evidence reference confinement and
link/traversal rejection remain in the shared path resolvers. No retained R4E
runtime artifact was changed: both status and diff over `.gitattributes` and
`artifacts/results/r4d-runtime-validation` were empty.

The repository-root `.gitattributes` remains exactly:

```gitattributes
/artifacts/results/r4d-runtime-validation/** -text
```

The participating attribute was inspected directly:

```powershell
git check-attr text -- artifacts/results/r4d-runtime-validation/run-c998a8c44c4c4f39bcda0aaac53e0578/commands/cmd-000005-798829e3487d4bda8f2f34be10083a13/stderr.txt
```

```text
artifacts/results/r4d-runtime-validation/run-c998a8c44c4c4f39bcda0aaac53e0578/commands/cmd-000005-798829e3487d4bda8f2f34be10083a13/stderr.txt: text: unset
```

This keeps Git line-ending conversion out of the retained raw-evidence tree; no
runtime evidence was rewritten to agree with Git normalization.

## Offline validation commands and real outputs

All commands in this section were run in this session from
`C:\DEV\ProdGuardSQL`. Exit codes and counts below are observed values.

### Metadata validator

Command:

```powershell
.\.venv\Scripts\python.exe -B .\evals\draft\validation\validate_draft.py
```

Exit code: 0.

```text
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
```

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

### Runtime schema Draft 7 check

Command:

```powershell
.\.venv\Scripts\python.exe -B -c "import json; from pathlib import Path; from jsonschema import Draft7Validator; schema=json.loads(Path(r'evals/draft/validation/runtime_evidence.schema.json').read_text(encoding='utf-8')); Draft7Validator.check_schema(schema); print('RUNTIME_SCHEMA_DRAFT7_SELF_CHECK: PASS')"
```

Exit code: 0.

```text
RUNTIME_SCHEMA_DRAFT7_SELF_CHECK: PASS
```

### Fixed-corpus digest check

The corrected command actually run was:

```powershell
.\.venv\Scripts\python.exe -B -c "import sys; from pathlib import Path; sys.path.insert(0, str(Path('evals/draft/validation').resolve())); import validate_runtime as runtime; actual = runtime._fixed_corpus_normalized_sha256(); expected = runtime.FIXED_CORPUS_NORMALIZED_SHA256; verdict = 'PASS' if actual == expected else 'FAIL'; print('FIXED_CORPUS_NORMALIZED_SHA256=' + actual); print('PINNED_FIXED_CORPUS_NORMALIZED_SHA256=' + expected); print('FIXED_CORPUS_DIGEST_CHECK=' + verdict); raise SystemExit(0 if actual == expected else 1)"
```

Exit code: 0.

```text
FIXED_CORPUS_NORMALIZED_SHA256=1f5ac1add98afca7594daf2feb80a0316d5e18d9755a3ca105afbe611e1ed3e1
PINNED_FIXED_CORPUS_NORMALIZED_SHA256=1f5ac1add98afca7594daf2feb80a0316d5e18d9755a3ca105afbe611e1ed3e1
FIXED_CORPUS_DIGEST_CHECK=PASS
```

### Full offline test suite

Command:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s .\evals\draft\validation\tests -p 'test_*.py' -v
```

Exit code: 0. The complete verbose output follows.

```text
test_canonicalization_preserves_row_order_and_json_types (test_runtime_harness.CanonicalizationAndQueryTests.test_canonicalization_preserves_row_order_and_json_types) ... ok
test_canonicalization_rejects_bad_shape_and_nonfinite_values (test_runtime_harness.CanonicalizationAndQueryTests.test_canonicalization_rejects_bad_shape_and_nonfinite_values) ... ok
test_fixed_snapshot_queries_are_explicit_and_deterministic (test_runtime_harness.CanonicalizationAndQueryTests.test_fixed_snapshot_queries_are_explicit_and_deterministic) ... ok
test_materialized_query_is_command_local_and_hash_bound (test_runtime_harness.CanonicalizationAndQueryTests.test_materialized_query_is_command_local_and_hash_bound) ... ok
test_string_key_order_is_preserved_without_python_collation_emulation (test_runtime_harness.CanonicalizationAndQueryTests.test_string_key_order_is_preserved_without_python_collation_emulation) ... ok
test_table_catalog_is_exact (test_runtime_harness.CanonicalizationAndQueryTests.test_table_catalog_is_exact) ... ok
test_command_output_policies_are_explicit_and_submitted_stderr_is_retained (test_runtime_harness.DurableCommandTests.test_command_output_policies_are_explicit_and_submitted_stderr_is_retained) ... ok
test_empty_launch_exception_message_gets_durable_fallback (test_runtime_harness.DurableCommandTests.test_empty_launch_exception_message_gets_durable_fallback) ... ok
test_empty_wait_exception_message_gets_durable_fallback (test_runtime_harness.DurableCommandTests.test_empty_wait_exception_message_gets_durable_fallback) ... ok
test_launch_exception_is_sanitized_and_durable (test_runtime_harness.DurableCommandTests.test_launch_exception_is_sanitized_and_durable) ... ok
test_launch_plus_fsync_failure_preserves_launch_exception (test_runtime_harness.DurableCommandTests.test_launch_plus_fsync_failure_preserves_launch_exception) ... ok
test_malformed_parser_result_is_finalized_as_parser_exception (test_runtime_harness.DurableCommandTests.test_malformed_parser_result_is_finalized_as_parser_exception) ... ok
test_nonzero_is_durable_before_raise (test_runtime_harness.DurableCommandTests.test_nonzero_is_durable_before_raise) ... ok
test_output_fsync_failure_is_finalized_before_raise (test_runtime_harness.DurableCommandTests.test_output_fsync_failure_is_finalized_before_raise) ... ok
test_output_open_failure_is_durable_and_never_launches (test_runtime_harness.DurableCommandTests.test_output_open_failure_is_durable_and_never_launches) ... ok
test_parser_runs_only_after_capture_and_persists_final_status (test_runtime_harness.DurableCommandTests.test_parser_runs_only_after_capture_and_persists_final_status) ... ok
test_real_child_is_repository_python_only (test_runtime_harness.DurableCommandTests.test_real_child_is_repository_python_only) ... ok
test_required_output_classes_reject_zero_stdout_but_optional_classes_allow_it (test_runtime_harness.DurableCommandTests.test_required_output_classes_reject_zero_stdout_but_optional_classes_allow_it) ... ok
test_scalar_and_authentication_encoding_failures_identify_stream (test_runtime_harness.DurableCommandTests.test_scalar_and_authentication_encoding_failures_identify_stream) ... ok
test_scalar_and_authentication_policies_parse_and_fail_closed_on_stderr (test_runtime_harness.DurableCommandTests.test_scalar_and_authentication_policies_parse_and_fail_closed_on_stderr) ... ok
test_success_is_write_first_and_finalizes_evidence (test_runtime_harness.DurableCommandTests.test_success_is_write_first_and_finalizes_evidence) ... ok
test_timeout_plus_fsync_failure_still_finalizes_result (test_runtime_harness.DurableCommandTests.test_timeout_plus_fsync_failure_still_finalizes_result) ... ok
test_timeout_plus_stream_failure_records_incomplete_capture (test_runtime_harness.DurableCommandTests.test_timeout_plus_stream_failure_records_incomplete_capture) ... ok
test_timeout_retains_partial_streams_before_raise (test_runtime_harness.DurableCommandTests.test_timeout_retains_partial_streams_before_raise) ... ok
test_wait_and_reap_plus_fsync_failures_still_finalize_result (test_runtime_harness.DurableCommandTests.test_wait_and_reap_plus_fsync_failures_still_finalize_result) ... ok
test_wait_plus_stream_failure_preserves_both_facts (test_runtime_harness.DurableCommandTests.test_wait_plus_stream_failure_preserves_both_facts) ... ok
test_snapshot_state_is_hash_bound_and_keeps_metadata_separate (test_runtime_harness.EvidenceBuilderTests.test_snapshot_state_is_hash_bound_and_keeps_metadata_separate) ... ok
test_snapshot_state_rejects_case_table_columns_and_query_drift (test_runtime_harness.EvidenceBuilderTests.test_snapshot_state_rejects_case_table_columns_and_query_drift) ... ok
test_sqlcmd_identity_uses_retained_content_not_filename (test_runtime_harness.EvidenceBuilderTests.test_sqlcmd_identity_uses_retained_content_not_filename) ... ok
test_absolute_traversal_drive_and_missing_paths_are_rejected (test_runtime_harness.FixedCorpusBoundaryTests.test_absolute_traversal_drive_and_missing_paths_are_rejected) ... ok
test_case_path_identity_mismatch_is_rejected (test_runtime_harness.FixedCorpusBoundaryTests.test_case_path_identity_mismatch_is_rejected) ... ok
test_contract_target_table_drift_is_rejected (test_runtime_harness.FixedCorpusBoundaryTests.test_contract_target_table_drift_is_rejected) ... ok
test_fixed_corpus_content_drift_is_rejected (test_runtime_harness.FixedCorpusBoundaryTests.test_fixed_corpus_content_drift_is_rejected) ... ok
test_manifest_pending_set_drift_is_rejected (test_runtime_harness.FixedCorpusBoundaryTests.test_manifest_pending_set_drift_is_rejected) ... ok
test_manifest_selects_exact_nine_and_contract_tables_match (test_runtime_harness.FixedCorpusBoundaryTests.test_manifest_selects_exact_nine_and_contract_tables_match) ... ok
test_symlinked_ancestor_is_rejected (test_runtime_harness.FixedCorpusBoundaryTests.test_symlinked_ancestor_is_rejected) ... ok
test_all_fixed_docker_specs_cross_offline_runner_with_safe_environment (test_runtime_harness.FutureCommandFactoryTests.test_all_fixed_docker_specs_cross_offline_runner_with_safe_environment) ... ok
test_future_container_argv_is_fixed_isolated_and_passwordless (test_runtime_harness.FutureCommandFactoryTests.test_future_container_argv_is_fixed_isolated_and_passwordless) ... ok
test_future_docker_child_environment_is_fixed_and_provider_key_free (test_runtime_harness.FutureCommandFactoryTests.test_future_docker_child_environment_is_fixed_and_provider_key_free) ... ok
test_future_query_staging_and_docker_cp_are_fixed (test_runtime_harness.FutureCommandFactoryTests.test_future_query_staging_and_docker_cp_are_fixed) ... ok
test_readiness_poll_is_one_fixed_quiet_predicate_without_internal_loop (test_runtime_harness.FutureCommandFactoryTests.test_readiness_poll_is_one_fixed_quiet_predicate_without_internal_loop) ... ok
test_runtime_evidence_gitattributes_policy_is_narrow_and_root_anchored (test_runtime_harness.FutureCommandFactoryTests.test_runtime_evidence_gitattributes_policy_is_narrow_and_root_anchored) ... ok
test_snapshot_command_spec_binds_query_table_context_container_and_input (test_runtime_harness.FutureCommandFactoryTests.test_snapshot_command_spec_binds_query_table_context_container_and_input) ... ok
test_sqlcmd_snapshot_options_and_argv_are_exact (test_runtime_harness.FutureCommandFactoryTests.test_sqlcmd_snapshot_options_and_argv_are_exact) ... ok
test_child_entrypoint_uses_only_repository_python_and_ignores_live_env_hint (test_runtime_harness.OfflineEntrypointTests.test_child_entrypoint_uses_only_repository_python_and_ignores_live_env_hint) ... ok
test_extra_argument_is_refused (test_runtime_harness.OfflineEntrypointTests.test_extra_argument_is_refused) ... ok
test_main_refuses_live_execution_and_never_calls_launcher (test_runtime_harness.OfflineEntrypointTests.test_main_refuses_live_execution_and_never_calls_launcher) ... ok
test_atomic_interruption_never_replaces_complete_record (test_runtime_harness.RedactionAndAtomicityTests.test_atomic_interruption_never_replaces_complete_record) ... ok
test_atomic_json_rejects_nonfinite_numbers (test_runtime_harness.RedactionAndAtomicityTests.test_atomic_json_rejects_nonfinite_numbers) ... ok
test_complete_loader_rejects_cross_record_live_mode_claims (test_runtime_harness.RedactionAndAtomicityTests.test_complete_loader_rejects_cross_record_live_mode_claims) ... ok
test_complete_loader_rejects_linked_record_or_companion (test_runtime_harness.RedactionAndAtomicityTests.test_complete_loader_rejects_linked_record_or_companion) ... ok
test_complete_result_loader_binds_command_output_class (test_runtime_harness.RedactionAndAtomicityTests.test_complete_result_loader_binds_command_output_class) ... ok
test_complete_result_loader_binds_directory_companions_and_sizes (test_runtime_harness.RedactionAndAtomicityTests.test_complete_result_loader_binds_directory_companions_and_sizes) ... ok
test_complete_result_loader_rejects_same_size_stream_hash_tampering (test_runtime_harness.RedactionAndAtomicityTests.test_complete_result_loader_rejects_same_size_stream_hash_tampering) ... ok
test_empty_and_short_generic_secrets_are_rejected_before_redaction (test_runtime_harness.RedactionAndAtomicityTests.test_empty_and_short_generic_secrets_are_rejected_before_redaction) ... ok
test_generated_live_sql_credential_shape_is_redacted_without_registration (test_runtime_harness.RedactionAndAtomicityTests.test_generated_live_sql_credential_shape_is_redacted_without_registration) ... ok
test_linked_evidence_root_is_rejected_before_write_or_launch (test_runtime_harness.RedactionAndAtomicityTests.test_linked_evidence_root_is_rejected_before_write_or_launch) ... ok
test_overlapping_secret_values_redact_longest_first_across_chunks (test_runtime_harness.RedactionAndAtomicityTests.test_overlapping_secret_values_redact_longest_first_across_chunks) ... ok
test_parser_detail_keys_and_values_are_redacted (test_runtime_harness.RedactionAndAtomicityTests.test_parser_detail_keys_and_values_are_redacted) ... ok
test_password_option_prefixes_are_rejected (test_runtime_harness.RedactionAndAtomicityTests.test_password_option_prefixes_are_rejected) ... ok
test_runner_redacts_split_streams_and_entire_artifact_tree (test_runtime_harness.RedactionAndAtomicityTests.test_runner_redacts_split_streams_and_entire_artifact_tree) ... ok
test_secret_in_argv_refuses_launch_and_persists_only_redaction (test_runtime_harness.RedactionAndAtomicityTests.test_secret_in_argv_refuses_launch_and_persists_only_redaction) ... ok
test_sensitive_environment_value_is_automatically_redacted (test_runtime_harness.RedactionAndAtomicityTests.test_sensitive_environment_value_is_automatically_redacted) ... ok
test_streaming_redaction_handles_every_secret_chunk_split (test_runtime_harness.RedactionAndAtomicityTests.test_streaming_redaction_handles_every_secret_chunk_split) ... ok
test_case_runtime_bundle_rejects_broken_completed_and_blocking_references (test_runtime_harness.RuntimeEvidenceSchemaTests.test_case_runtime_bundle_rejects_broken_completed_and_blocking_references) ... ok
test_case_runtime_matched_allows_expected_non_idempotency_defect (test_runtime_harness.RuntimeEvidenceSchemaTests.test_case_runtime_matched_allows_expected_non_idempotency_defect) ... ok
test_case_runtime_matched_bundle_is_complete_and_valid (test_runtime_harness.RuntimeEvidenceSchemaTests.test_case_runtime_matched_bundle_is_complete_and_valid) ... ok
test_case_runtime_mismatched_requires_complete_retained_mismatch (test_runtime_harness.RuntimeEvidenceSchemaTests.test_case_runtime_mismatched_requires_complete_retained_mismatch) ... ok
test_case_runtime_rejects_expected_observation_drift (test_runtime_harness.RuntimeEvidenceSchemaTests.test_case_runtime_rejects_expected_observation_drift) ... ok
test_case_runtime_rejects_fixed_artifact_hash_drift (test_runtime_harness.RuntimeEvidenceSchemaTests.test_case_runtime_rejects_fixed_artifact_hash_drift) ... ok
test_case_runtime_rejects_offline_matched_claim (test_runtime_harness.RuntimeEvidenceSchemaTests.test_case_runtime_rejects_offline_matched_claim) ... ok
test_case_runtime_schema_rejects_missing_completed_evidence (test_runtime_harness.RuntimeEvidenceSchemaTests.test_case_runtime_schema_rejects_missing_completed_evidence) ... ok
test_complete_bundle_rejects_condition_diff_binding_and_submitted_argv_drift (test_runtime_harness.RuntimeEvidenceSchemaTests.test_complete_bundle_rejects_condition_diff_binding_and_submitted_argv_drift) ... ok
test_each_offline_record_shape_has_a_valid_example (test_runtime_harness.RuntimeEvidenceSchemaTests.test_each_offline_record_shape_has_a_valid_example) ... ok
test_error_comparison_replays_full_block_scoped_case09_and_case10_signatures (test_runtime_harness.RuntimeEvidenceSchemaTests.test_error_comparison_replays_full_block_scoped_case09_and_case10_signatures) ... ok
test_live_result_observation_matches_process_launch_state (test_runtime_harness.RuntimeEvidenceSchemaTests.test_live_result_observation_matches_process_launch_state) ... ok
test_offline_records_cannot_claim_live_observations (test_runtime_harness.RuntimeEvidenceSchemaTests.test_offline_records_cannot_claim_live_observations) ... ok
test_readiness_records_are_strict_and_semantically_distinct (test_runtime_harness.RuntimeEvidenceSchemaTests.test_readiness_records_are_strict_and_semantically_distinct) ... ok
test_runner_emitted_command_and_result_conform_to_runtime_schema (test_runtime_harness.RuntimeEvidenceSchemaTests.test_runner_emitted_command_and_result_conform_to_runtime_schema) ... ok
test_runtime_validation_enforces_timestamp_format (test_runtime_harness.RuntimeEvidenceSchemaTests.test_runtime_validation_enforces_timestamp_format) ... ok
test_schema_is_valid_draft7 (test_runtime_harness.RuntimeEvidenceSchemaTests.test_schema_is_valid_draft7) ... ok
test_schema_rejects_password_forms_provider_env_and_mismatched_executable (test_runtime_harness.RuntimeEvidenceSchemaTests.test_schema_rejects_password_forms_provider_env_and_mismatched_executable) ... ok
test_sqlcmd_identity_control_environment_provenance_is_fixed_but_truthful (test_runtime_harness.RuntimeEvidenceSchemaTests.test_sqlcmd_identity_control_environment_provenance_is_fixed_but_truthful) ... ok
test_arbitrary_hex_wrapping_case_unicode_and_empty_array (test_runtime_harness.SnapshotParserTests.test_arbitrary_hex_wrapping_case_unicode_and_empty_array) ... ok
test_hex_transport_preserves_lf_crlf_and_canonical_hashes (test_runtime_harness.SnapshotParserTests.test_hex_transport_preserves_lf_crlf_and_canonical_hashes) ... ok
test_invalid_duplicate_key_and_truncated_json_fail_closed (test_runtime_harness.SnapshotParserTests.test_invalid_duplicate_key_and_truncated_json_fail_closed) ... ok
test_invalid_odd_corrupt_and_truncated_hex_payloads_fail_closed (test_runtime_harness.SnapshotParserTests.test_invalid_odd_corrupt_and_truncated_hex_payloads_fail_closed) ... ok
test_missing_duplicate_reversed_and_blank_sentinels_fail_closed (test_runtime_harness.SnapshotParserTests.test_missing_duplicate_reversed_and_blank_sentinels_fail_closed) ... ok
test_shape_columns_encoding_and_source_type_fail_closed (test_runtime_harness.SnapshotParserTests.test_shape_columns_encoding_and_source_type_fail_closed) ... ok
test_types_duplicate_keys_and_row_order_fail_closed (test_runtime_harness.SnapshotParserTests.test_types_duplicate_keys_and_row_order_fail_closed) ... ok
test_unexpected_surrounding_output_and_stderr_fail_closed (test_runtime_harness.SnapshotParserTests.test_unexpected_surrounding_output_and_stderr_fail_closed) ... ok
test_wrapped_hex_utf16le_unicode_and_bom_parse (test_runtime_harness.SnapshotParserTests.test_wrapped_hex_utf16le_unicode_and_bom_parse) ... ok
test_wrapped_multiline_json_and_bom_parse (test_runtime_harness.SnapshotParserTests.test_wrapped_multiline_json_and_bom_parse)
Preserve the original R4A regression under the revised transport. ... ok
test_adapter_factory_exception_retains_safe_fail_closed_diagnostic (test_runtime_live_orchestration.LiveOrchestrationTests.test_adapter_factory_exception_retains_safe_fail_closed_diagnostic) ... ok
test_all_fifteen_preexecution_failures_keep_submitted_callback_zero (test_runtime_live_orchestration.LiveOrchestrationTests.test_all_fifteen_preexecution_failures_keep_submitted_callback_zero) ... ok
test_authorization_gate_precedes_adapter_construction (test_runtime_live_orchestration.LiveOrchestrationTests.test_authorization_gate_precedes_adapter_construction) ... ok
test_case_07_expected_defect_can_match_with_failed_idempotency (test_runtime_live_orchestration.LiveOrchestrationTests.test_case_07_expected_defect_can_match_with_failed_idempotency) ... ok
test_cleanup_failure_is_independent_and_prevents_pass (test_runtime_live_orchestration.LiveOrchestrationTests.test_cleanup_failure_is_independent_and_prevents_pass) ... ok
test_cli_rejects_every_argument_before_adapter_construction (test_runtime_live_orchestration.LiveOrchestrationTests.test_cli_rejects_every_argument_before_adapter_construction) ... ok
test_concrete_sqlcmd_identity_uses_exact_underscore_purpose (test_runtime_live_orchestration.LiveOrchestrationTests.test_concrete_sqlcmd_identity_uses_exact_underscore_purpose) ... ok
test_configuration_and_concrete_command_scope_are_fixed (test_runtime_live_orchestration.LiveOrchestrationTests.test_configuration_and_concrete_command_scope_are_fixed) ... ok
test_defensive_outer_exception_retains_gate_and_redacts_exact_secret (test_runtime_live_orchestration.LiveOrchestrationTests.test_defensive_outer_exception_retains_gate_and_redacts_exact_secret) ... ok
test_empty_outer_exception_message_uses_nonempty_fallback (test_runtime_live_orchestration.LiveOrchestrationTests.test_empty_outer_exception_message_uses_nonempty_fallback) ... ok
test_exact_authorized_main_wires_concrete_adapter_factory (test_runtime_live_orchestration.LiveOrchestrationTests.test_exact_authorized_main_wires_concrete_adapter_factory) ... ok
test_failed_expected_error_comparison_is_persisted_before_abort (test_runtime_live_orchestration.LiveOrchestrationTests.test_failed_expected_error_comparison_is_persisted_before_abort) ... ok
test_failure_in_one_case_cannot_continue_to_next_contaminated_case (test_runtime_live_orchestration.LiveOrchestrationTests.test_failure_in_one_case_cannot_continue_to_next_contaminated_case) ... ok
test_first_run_contract_match_requires_declared_exact_row_total (test_runtime_live_orchestration.LiveOrchestrationTests.test_first_run_contract_match_requires_declared_exact_row_total) ... ok
test_identity_readiness_gate_is_called_once_before_authentication (test_runtime_live_orchestration.LiveOrchestrationTests.test_identity_readiness_gate_is_called_once_before_authentication) ... ok
test_live_result_records_hash_both_retained_streams (test_runtime_live_orchestration.LiveOrchestrationTests.test_live_result_records_hash_both_retained_streams) ... ok
test_live_scalar_parser_keeps_stream_encoding_failures_distinct (test_runtime_live_orchestration.LiveOrchestrationTests.test_live_scalar_parser_keeps_stream_encoding_failures_distinct) ... ok
test_low_level_executor_rejects_unpinned_and_credential_argv (test_runtime_live_orchestration.LiveOrchestrationTests.test_low_level_executor_rejects_unpinned_and_credential_argv) ... ok
test_metadata_eligibility_is_sidecar_only_and_requires_all_nine_matched (test_runtime_live_orchestration.LiveOrchestrationTests.test_metadata_eligibility_is_sidecar_only_and_requires_all_nine_matched) ... ok
test_mismatch_retains_complete_cases_but_suppresses_metadata_update (test_runtime_live_orchestration.LiveOrchestrationTests.test_mismatch_retains_complete_cases_but_suppresses_metadata_update) ... ok
test_outer_diagnostic_sanitizer_failure_uses_fixed_safe_fallback (test_runtime_live_orchestration.LiveOrchestrationTests.test_outer_diagnostic_sanitizer_failure_uses_fixed_safe_fallback) ... ok
test_outer_diagnostic_sanitizer_lookup_failure_stays_fail_closed (test_runtime_live_orchestration.LiveOrchestrationTests.test_outer_diagnostic_sanitizer_lookup_failure_stays_fail_closed) ... ok
test_pathological_exception_type_and_string_remain_fail_closed (test_runtime_live_orchestration.LiveOrchestrationTests.test_pathological_exception_type_and_string_remain_fail_closed) ... ok
test_readiness_bundle_rejects_tampered_attempt_interpretation (test_runtime_live_orchestration.LiveOrchestrationTests.test_readiness_bundle_rejects_tampered_attempt_interpretation) ... ok
test_readiness_exit_one_with_stderr_is_infrastructure_failure (test_runtime_live_orchestration.LiveOrchestrationTests.test_readiness_exit_one_with_stderr_is_infrastructure_failure) ... ok
test_readiness_exit_one_with_stdout_and_empty_stderr_is_not_ready (test_runtime_live_orchestration.LiveOrchestrationTests.test_readiness_exit_one_with_stdout_and_empty_stderr_is_not_ready) ... ok
test_readiness_exit_zero_empty_stderr_is_ready (test_runtime_live_orchestration.LiveOrchestrationTests.test_readiness_exit_zero_empty_stderr_is_ready) ... ok
test_readiness_exit_zero_with_stderr_is_infrastructure_failure (test_runtime_live_orchestration.LiveOrchestrationTests.test_readiness_exit_zero_with_stderr_is_infrastructure_failure) ... ok
test_readiness_exit_zero_with_stdout_and_empty_stderr_is_ready (test_runtime_live_orchestration.LiveOrchestrationTests.test_readiness_exit_zero_with_stdout_and_empty_stderr_is_ready) ... ok
test_readiness_launch_failure_retains_write_first_evidence (test_runtime_live_orchestration.LiveOrchestrationTests.test_readiness_launch_failure_retains_write_first_evidence) ... ok
test_readiness_marker_absent_is_clean_not_ready (test_runtime_live_orchestration.LiveOrchestrationTests.test_readiness_marker_absent_is_clean_not_ready) ... ok
test_readiness_missing_errorlog_is_clean_not_ready (test_runtime_live_orchestration.LiveOrchestrationTests.test_readiness_missing_errorlog_is_clean_not_ready) ... ok
test_readiness_not_ready_then_ready_keeps_attempts_distinct (test_runtime_live_orchestration.LiveOrchestrationTests.test_readiness_not_ready_then_ready_keeps_attempts_distinct) ... ok
test_readiness_timeout_retains_every_clean_not_ready_attempt (test_runtime_live_orchestration.LiveOrchestrationTests.test_readiness_timeout_retains_every_clean_not_ready_attempt) ... ok
test_readiness_unexpected_exit_is_infrastructure_failure (test_runtime_live_orchestration.LiveOrchestrationTests.test_readiness_unexpected_exit_is_infrastructure_failure) ... ok
test_ready_summary_references_and_validates_every_poll (test_runtime_live_orchestration.LiveOrchestrationTests.test_ready_summary_references_and_validates_every_poll) ... ok
test_submitted_script_binding_and_expected_error_signatures_are_exact (test_runtime_live_orchestration.LiveOrchestrationTests.test_submitted_script_binding_and_expected_error_signatures_are_exact) ... ok
test_submitted_script_binding_record_matches_runtime_schema (test_runtime_live_orchestration.LiveOrchestrationTests.test_submitted_script_binding_record_matches_runtime_schema) ... ok
test_success_uses_exact_global_and_nine_case_order (test_runtime_live_orchestration.LiveOrchestrationTests.test_success_uses_exact_global_and_nine_case_order) ... ok
test_wrapped_adapter_callback_exception_uses_exact_value_redactor (test_runtime_live_orchestration.LiveOrchestrationTests.test_wrapped_adapter_callback_exception_uses_exact_value_redactor) ... ok

----------------------------------------------------------------------
Ran 133 tests in 154.595s

OK
```

The exact final result is **133 tests, OK, exit 0**. This differs from the
handoff's earlier 131-test statement. A separate static count in this session
found 107 test methods at `HEAD` and 133 in the inherited worktree, for 26 added
test methods:

```text
HEAD_TEST_METHODS=107
WORKTREE_TEST_METHODS=133
ADDED_TEST_METHODS=26
```

No count was copied or rounded from an earlier phase.

### Ground-truth and execution-status cross-check

Command:

```powershell
@'
import json
from pathlib import Path
expected_pending = ["case_01", "case_02", "case_06", "case_07", "case_08", "case_09", "case_10", "case_11", "case_12"]
files = sorted(Path("evals/draft/ground_truth").glob("case_*.yaml"))
records = [json.loads(path.read_text(encoding="utf-8")) for path in files]
manifest = json.loads(Path("evals/draft/manifest.yaml").read_text(encoding="utf-8"))
draft = sum(item.get("status") == "DRAFT_UNREVIEWED" for item in records)
gt_pending = sorted(item["case_id"] for item in records if item["execution"]["execution_validation"] == "PENDING")
gt_not_required = sorted(item["case_id"] for item in records if item["execution"]["execution_validation"] == "NOT_REQUIRED")
manifest_pending = sorted(item["case_id"] for item in manifest["cases"] if item["execution_validation"] == "PENDING")
manifest_not_required = sorted(item["case_id"] for item in manifest["cases"] if item["execution_validation"] == "NOT_REQUIRED")
ok = len(files) == 12 and draft == 12 and gt_pending == expected_pending and manifest_pending == expected_pending and len(gt_not_required) == 3 and gt_not_required == manifest_not_required
print(f"GROUND_TRUTH_LABELS_DRAFT_UNREVIEWED={draft}/{len(files)}")
print(f"GROUND_TRUTH_EXECUTION_PENDING={len(gt_pending)}")
print(f"MANIFEST_EXECUTION_PENDING={len(manifest_pending)}")
print("PENDING_CASE_IDS=" + ",".join(gt_pending))
print(f"EXECUTION_NOT_REQUIRED={len(gt_not_required)}")
print("CORPUS_STATUS_CHECK=" + ("PASS" if ok else "FAIL"))
raise SystemExit(0 if ok else 1)
'@ | .\.venv\Scripts\python.exe -B -
```

Exit code: 0.

```text
GROUND_TRUTH_LABELS_DRAFT_UNREVIEWED=12/12
GROUND_TRUTH_EXECUTION_PENDING=9
MANIFEST_EXECUTION_PENDING=9
PENDING_CASE_IDS=case_01,case_02,case_06,case_07,case_08,case_09,case_10,case_11,case_12
EXECUTION_NOT_REQUIRED=3
CORPUS_STATUS_CHECK=PASS
```

Therefore 12/12 labels remain `DRAFT_UNREVIEWED`; the nine fixed SQL cases 01,
02, and 06-12 remain `PENDING`; cases 03-05 remain `NOT_REQUIRED`. No label was
moved to `SQLSERVER_VERIFIED`.

### Protected-corpus status

The required porcelain command was run:

```powershell
git status --porcelain=v1 -- evals/draft/cases evals/draft/contracts evals/draft/ground_truth evals/draft/fixtures evals/draft/manifest.yaml
```

Exit code: 0. Stdout contained no porcelain records. Git wrote only these two
environmental warnings to stderr:

```text
warning: unable to access 'C:\Users\panka/.config/git/ignore': Permission denied
warning: unable to access 'C:\Users\panka/.config/git/ignore': Permission denied
```

It was repeated with the already tracked repository ignore file supplied as the
per-command global excludes file, avoiding the inaccessible user-level file:

```powershell
git -c core.excludesFile=C:/DEV/ProdGuardSQL/.gitignore status --porcelain=v1 -- evals/draft/cases evals/draft/contracts evals/draft/ground_truth evals/draft/fixtures evals/draft/manifest.yaml
```

Exit code: 0; output was empty. The protected corpus is untouched.

### Frozen-corpus and product-preservation checks

Command:

```powershell
$frozenExists = Test-Path -LiteralPath '.\evals\frozen'; "EVALS_FROZEN_EXISTS=$frozenExists"; if ($frozenExists) { exit 1 }
```

Exit code: 0.

```text
EVALS_FROZEN_EXISTS=False
```

No product-path change was present:

```powershell
git -c core.excludesFile=C:/DEV/ProdGuardSQL/.gitignore status --porcelain=v1 -- frontier-kit src app
```

Exit code: 0; output was empty. Root directory enumeration contained no root
`src` or `app` directory, and the manifest still records:

```text
"detector": {
  "status": "NOT_STARTED"
}
```

This phase preserved the supervisor-confirmed absence of a ProdGuard product
implementation. The worktree changes are confined to validation infrastructure,
its tests, the R4F review, and this trajectory; no detector/product code was
created or changed.

## Prohibited-action ledger

This phase executed no Docker CLI command, no sqlcmd command, no SQL Server or
LocalDB operation, no submitted corpus T-SQL, no baseline, and no OpenAI or other
model API. The full suite used repository Python plus fake/mock process objects;
the runtime self-check explicitly refused live execution and reported
`DOCKER_SQL_SQLCMD_API_EXECUTION: NOT_INVOKED`.

No private/production database or data source was contacted. No secret value was
printed, logged, persisted, hashed, or staged. No `evals/frozen` directory was
created. No push, merge, force-push, reset, stash, amend, or history rewrite was
performed.

## Diagnostic commands that did not pass

Two read-only invocation mistakes were corrected without changing repository
content:

1. The first fixed-digest Python one-liner used an incorrectly nested quoted
   f-string. Python exited 1 before importing or executing repository logic with:

   ```text
   SyntaxError: unterminated string literal (detected at line 1)
   ```

   The corrected command and its real passing output are recorded above.

2. An attempt to avoid the inaccessible global excludes warning used
   `-c core.excludesFile=NUL`. Git exited 128 with:

   ```text
   fatal: cannot use NUL as an exclude file
   ```

   The command was repeated successfully with the tracked absolute `.gitignore`
   path, as recorded above.

Neither failed diagnostic launched any external runtime or changed a file.

## Review reconciliation and session-authored changes

`reviews/09_R4F_REMEDIATION.md` was compared with the current code. Two minimal
factual corrections were made:

1. historical pre-remediation source line ranges are now explicitly scoped to
   starting commit `fef9179bab3bdd77f205ed90f8a77ecf58f289ff`;
2. the outer-diagnostic description now states that cleanup/residue failures
   populate the primary diagnostic only when no prior failure exists.

The review now records the passing offline closure of R4D-02 and expressly says
that this supplies no live evidence for R4D-01. No inherited source or test code
was changed by this completion session. The only other session-authored file is
this missing trajectory.

## Finding status

- `R4E-B01 = FIXED_OFFLINE` - exact per-attempt predicate, persistence, and
  fail-closed interpretation verified.
- `R4E-B02 = FIXED_OFFLINE` - concrete identity purpose is exactly
  `SQLCMD_IDENTITY` and remains strictly validated.
- `R4E-B03 = FIXED_OFFLINE` - truthful allowlisted environment names are retained
  and values are never recorded.
- `R4D-02 = CLOSED_OFFLINE` - safe primary outer-failure diagnostic and mock
  regressions passed.
- `R4D-01 = LIVE_VALIDATION_REQUIRED` - still open; no offline claim closes it.

## Exact commit boundary

Only these seven paths are authorized for the R4F commit:

1. `evals/draft/validation/runtime_evidence.schema.json`
2. `evals/draft/validation/tests/test_runtime_harness.py`
3. `evals/draft/validation/tests/test_runtime_live_orchestration.py`
4. `evals/draft/validation/validate_runtime.py`
5. `evals/draft/validation/validate_runtime_live.py`
6. `reviews/09_R4F_REMEDIATION.md`
7. `trajectories/build/PHASE_R4F_CODEX_OFFLINE_REMEDIATION.md`

The required commit subject is:

```text
test(eval): fix readiness polling and evidence provenance
```

The exact seven-path staging command was attempted and failed before the index
could be changed:

```powershell
git add -- evals/draft/validation/runtime_evidence.schema.json evals/draft/validation/tests/test_runtime_harness.py evals/draft/validation/tests/test_runtime_live_orchestration.py evals/draft/validation/validate_runtime.py evals/draft/validation/validate_runtime_live.py reviews/09_R4F_REMEDIATION.md trajectories/build/PHASE_R4F_CODEX_OFFLINE_REMEDIATION.md
```

```text
GIT_ADD_EXIT_CODE=128
fatal: Unable to create 'C:/DEV/ProdGuardSQL/.git/index.lock': Permission denied
```

`Test-Path .git/index.lock` returned `INDEX_LOCK_EXISTS=False`, proving this was
not a stale lock. `git diff --cached --name-status` remained empty, and
`git rev-parse HEAD` remained
`fef9179bab3bdd77f205ed90f8a77ecf58f289ff`. The execution environment exposes
`.git` read-only, so it cannot create the index lock, stage the allowlist, update
the branch, or create the required commit. No commit SHA was created and nothing
was pushed.

## Final result

Exact final test result: `Ran 133 tests in 154.595s` followed by `OK`, exit 0.

12/12 labels remain `DRAFT_UNREVIEWED`. Nine SQL cases remain `PENDING`.
`evals/frozen` is absent. No ProdGuard product implementation was added. No
Docker/sqlcmd/SQL/model API was executed.

The offline remediation and required evidence checks are complete, but Stage 010
cannot be completed because the required local commit is impossible under the
read-only `.git` permission boundary.

**PHASE_R4F_RESULT: BLOCKED**

**R4D-01 = LIVE_VALIDATION_REQUIRED**
