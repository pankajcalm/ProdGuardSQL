# ProdGuard SQL — R4F offline readiness and evidence-provenance remediation

**Recorded:** 2026-08-31 (America/New_York)

**Phase:** R4F — offline readiness and evidence-provenance remediation

**Starting commit:** `fef9179bab3bdd77f205ed90f8a77ecf58f289ff`

**Execution boundary:** Static inspection, validation/evidence infrastructure,
documentation, and fake/mock-only tests. No Docker CLI, sqlcmd, SQL Server,
LocalDB, submitted T-SQL, model API, baseline, frozen corpus, or ProdGuard
product implementation is authorized in this phase.

## Pre-implementation blocker register

This register was written against starting commit
`fef9179bab3bdd77f205ed90f8a77ecf58f289ff`, before changing the harness. All
source line ranges in this register refer to that starting commit. The
descriptions below come from the committed R4E evidence; they are not inferred
from a new live run.

### R4E-B01 — readiness stderr false failure

- **Disposition:** **ACCEPTED**.
- **Repository evidence:** `reviews/08_SQL_SERVER_RUNTIME_VALIDATION_RETRY.md`
  lines 80–116 records an exit-zero readiness command with 366 retained stderr
  bytes. Lines 99–103 identify six transient missing-errorlog diagnostics, and
  lines 105–111 explain that the later ready-marker match exited zero but the
  generic clean-stderr success check rejected the entire accumulated stream.
  The implementation at
  `evals/draft/validation/validate_runtime_live.py` lines 1292–1318 performs all
  60 probes in one shell loop and then applies `_require_success`.
- **Observable failure mode:** The server can reach its ready marker and the
  process can exit zero, yet normal early attempts contaminate the one combined
  stderr stream and cause a fail-closed `INFRASTRUCTURE_FAILURE`. Individual
  attempts and their interpretations are not durably distinguishable.
- **Remediation decision:** Replace the internal shell loop with a fixed
  Python-owned poll sequence. Every attempt will execute the fixed
  `test -f ... && grep -Fq ...` predicate through the existing fixed container
  command path, retain its own raw command/result evidence, and write a strict
  readiness-attempt record plus a final readiness-result record. Exit 1 with
  zero stderr means only `NOT_READY`; exit 0 with zero stderr means `READY`;
  nonempty stderr, launch/timeout failure, or another exit means `FAILURE`.
  Exhaustion means `READINESS_TIMEOUT`. No stderr text is suppressed or
  whitelisted.

### R4E-B02 — sqlcmd identity purpose mismatch

- **Disposition:** **ACCEPTED**.
- **Repository evidence:** `reviews/08_SQL_SERVER_RUNTIME_VALIDATION_RETRY.md`
  lines 192–198 states that `capture_sqlcmd_identity` leaves the generated
  purpose as `SQLCMD-IDENTITY`, while complete-bundle validation requires
  `SQLCMD_IDENTITY`. The concrete call at
  `evals/draft/validation/validate_runtime_live.py` lines 1423–1435 omits an
  explicit query identity; the executor default at lines 584–595 uppercases the
  hyphenated logical operation. The bundle validator at
  `evals/draft/validation/validate_runtime.py` lines 3203–3219 requires the
  underscore form.
- **Observable failure mode:** A future complete live case bundle would be
  rejected even if the sqlcmd help probe were otherwise authentic and complete.
- **Remediation decision:** Pass the exact fixed
  `_query_none("SQLCMD_IDENTITY")` identity at the concrete capture call. Keep
  the strict bundle requirement and add a concrete fake-process regression.

### R4E-B03 — host environment provenance policy mismatch

- **Disposition:** **ACCEPTED**.
- **Repository evidence:** `reviews/08_SQL_SERVER_RUNTIME_VALIDATION_RETRY.md`
  lines 199–203 records that the concrete command truthfully retained all seven
  present allowlisted host names (`PATH`, `PATHEXT`, `SYSTEMROOT`, `TEMP`, `TMP`,
  `USERPROFILE`, and `WINDIR`), while complete-bundle validation required only
  three. The producer at `validate_runtime_live.py` line 601 records the sorted
  names actually passed. `validate_runtime.py` lines 237–245 defines the fixed
  host allowlist; lines 3813–3835 already define its required-base/subset policy;
  but lines 3212–3213 compare the identity command to the base names alone.
- **Observable failure mode:** Truthful command provenance from a supported
  Windows environment is rejected solely because optional fixed-allowlist host
  variables are present.
- **Remediation decision:** Preserve the truthful recorded names. Validate that
  they are sorted and unique, contain every required base name, are a subset of
  the fixed host allowlist, and contain no SQL Server credential/environment
  names. Do not compare to the replay host and do not relax the allowlist.

### R4D-02 — outer-handler diagnostic loss

- **Disposition:** **ACCEPTED**.
- **Repository evidence:** The prior targeted review left this static defect
  open. In `validate_runtime_live.py`, the adapter-construction handler at lines
  3437–3450 and defensive orchestration handler at lines 3624–3627 bind `exc`
  but discard both its type and message. `LiveRunReport` at lines 205–236 has no
  field in which to retain a safe diagnostic.
- **Observable failure mode:** A fail-closed report identifies only
  `UNEXPECTED_FAILURE`; the exception class, sanitized detail, and originating
  gate are irretrievably lost, making offline diagnosis ambiguous.
- **Remediation decision:** Add a narrow immutable diagnostic to the run report,
  created before outer failure classification is assigned. It retains the
  originating fixed gate, exception class, and credential-redacted message.
  Normal and authorization-refusal reports retain no diagnostic. Fail-closed
  classification, cleanup, and residue checks remain unchanged.

### R4D-01 — concrete full-corpus live execution

`R4D-01 = LIVE_VALIDATION_REQUIRED`. Fake and mocked tests cannot prove a real
full run of `ConcreteProductionAdapter`; only a separately authorized live run
can close it.

## Evidence-provenance policy

The repository-root `.gitattributes` contains exactly:

```gitattributes
/artifacts/results/r4d-runtime-validation/** -text
```

This root-anchored recursive rule applies only to retained R4 runtime evidence.
It prevents Git line-ending conversion from rewriting bytes whose raw execution
hashes are retained. It does not apply to governing Markdown, draft corpus SQL,
JSON/YAML corpus metadata, or binary source artifacts. The existing rule is
retained unchanged.

Three hash domains remain deliberately distinct:

1. **Raw bytes.** `stdout_sha256` and `stderr_sha256` hash the retained stream
   bytes; `probe_output_sha256` hashes the retained sqlcmd-help stdout bytes;
   server/authentication output hashes hash their retained stdout bytes;
   submitted-script binding hashes hash the committed or container-staged SQL
   file bytes; per-artifact script, seed, contract, ground-truth, schema, and
   query hashes hash the identified file or fixed generated-query UTF-8 bytes.
   None of these hashes applies checkout newline normalization after capture.
2. **Canonical parsed content.** Snapshot `canonical_json_sha256` hashes the
   parsed row array rendered by the fixed JSON canonicalization algorithm. It is
   not a hash of stdout or of a JSON file's physical bytes.
3. **Normalized repository text.** The one fixed-corpus digest walks the locked
   path set and deliberately converts CRLF to LF before hashing path/content
   frames. It is not used as a raw retained-evidence hash.

No generated R4E evidence is rewritten by this remediation.

## Implemented remediation

### R4E-B01

The one-shell-loop readiness command was replaced with a Python-owned, fixed
60-attempt poll sequence at a fixed two-second interval. Each process has a
30-second fixed timeout and exact command purpose
`CONTAINER_READINESS_POLL`. The sole shell predicate is:

```sh
test -f /var/opt/mssql/log/errorlog && grep -Fq 'SQL Server is now ready for client connections' /var/opt/mssql/log/errorlog
```

The raw `RESULT` layer is unchanged: a clean exit 1 remains
`PROCESS_EXIT_NONZERO`; it is not relabelled as success. A strict
`READINESS_ATTEMPT` record assigns the higher-level `NOT_READY`, `READY`, or
`FAILURE` interpretation. A strict `READINESS_RESULT` references every ordered
attempt and terminates as `READY`, `READINESS_TIMEOUT`, or `FAILURE`.

The cross-record validator confines every path to one evidence root, requires
the exact companion command/result pair, fixed argv/purpose/timeout/environment,
final process shape, raw stream byte counts and SHA-256 values, sequential
attempt numbering, and terminal-summary cardinality. Exit 1 is `NOT_READY` only
when the process exited normally with retained stderr empty. Exit 0 is `READY`
only under the same process conditions. Stdout bytes are retained and hashed but
do not change the approved exit/stderr interpretation table. Any stderr byte,
an unexpected exit, timeout, launch failure, capture failure, or other
contradictory result is `FAILURE`. This does not whitelist or suppress stderr
text.

### R4E-B02 and R4E-B03

The concrete sqlcmd-help capture now binds the exact underscore purpose
`SQLCMD_IDENTITY`. Complete-bundle validation remains strict.

The sqlcmd identity provenance validator now accepts the canonical sorted list
actually passed when it contains all base host names and only optional members
of `FUTURE_DOCKER_HOST_ENV_ALLOWLIST`. It rejects a missing base name, unknown or
private name, SQL Server environment name, duplicate, or noncanonical order. It
never substitutes the replay host's environment and never removes a truthful
recorded name.

### R4D-02

`LiveRunReport` now carries an optional immutable
`OUTER_FAILURE_DIAGNOSTIC`. Factory, wrapped-callback, and defensive
orchestration failures retain the fixed originating gate, normalized exception
class, and sanitized message before classification is assigned. Cleanup and
residue exceptions populate that same primary diagnostic when no earlier
failure classification exists; they never overwrite an earlier diagnostic.
After adapter construction, the original chained exception is passed through
the adapter executor's exact-value redactor; the generic redactor also covers
provider credential shapes, authorization headers, private repository paths,
and the generated disposable SQL credential shape. Redactor lookup, redactor
execution, exception-name extraction, and exception-string extraction all fail
to fixed omission/fallback text. No raw exception detail is used as a fallback.
Status remains `BLOCKED`, and cleanup/residue behavior is unchanged.

The final offline gates recorded below passed, so
`R4D-02 = CLOSED_OFFLINE`. This does not supply the live evidence required for
R4D-01.

## Offline validation

Final command outputs and counts are recorded in
`trajectories/build/PHASE_R4F_CODEX_OFFLINE_REMEDIATION.md`.
