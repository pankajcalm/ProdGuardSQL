# Improvement changelog

What changed, why, and what it cost. Includes the things that went wrong,
because those are where the learning is.

## Hot take — the primary failure lesson

**The expensive failures were not in the product. They were in the harness that
was supposed to prove the product worked.**

Two authorized live SQL Server attempts were consumed before a single corpus
case executed. Neither failed because ProdGuard was wrong. Both failed because
the validation harness had defects that only a real SQL Server could reveal:

1. A readiness poll accumulated six transient `grep: no such file` diagnostics
   into one stderr stream, then exited 0. The fail-closed success check saw
   non-empty stderr and classified a healthy server as `INFRASTRUCTURE_FAILURE`.
2. After that was fixed, the very next attempt hit
   `Sqlcmd: The -h and the -y 0 options are mutually exclusive.` — a flag
   combination the harness both constructed *and* asserted as an invariant.

Both were invisible to 133 passing offline tests. Mocks agreed with the code
because the mocks were written from the same assumptions as the code.

The lesson generalises directly to what ProdGuard is for: **a test that never
touches the real system tests your model of the system, not the system.** That
is exactly why ProdGuard executes scripts in a real SQL Server instead of
reasoning about them, and it is why the baseline — which only reads the script —
misses the state-dependent defects.

The second-order lesson: when the harness broke, the fail-closed design meant it
reported `BLOCKED` rather than a false `PASS`. Failing closed cost two
authorizations. Failing open would have cost the integrity of the result.

## Timeline

| Phase | Change | Outcome |
|---|---|---|
| R4F | Readiness polling and evidence-provenance remediation | 133 tests pass; live blocker 1 fixed |
| R4E→R4G | First live attempt | BLOCKED at readiness — harness defect |
| R4G | Chunked snapshot transport, dropped `sqlcmd -y` | Live blocker 2 fixed |
| Live #2 | Second live attempt | **9/9 MATCHED** on SQL Server 16.0.4265.3 |
| Freeze | 12-case corpus frozen before any detector existed | `d86d178` |
| MVP | Parser, rules, verifier, agent, reports | 12/12 deterministic |
| Eval | Baseline + ProdGuard, N=3, 72 calls | F1 0.6833 → 1.0 |

## Changes that mattered

### 1. Readiness polling moved from shell loop to Python (R4F)

**Problem.** One in-container shell loop performed all 60 probes and accumulated
every attempt's stderr into a single stream. The server became ready and the
command exited 0, but earlier `grep: /var/opt/mssql/log/errorlog: No such file`
messages were still in stderr, so the fail-closed check rejected a successful
result.

**Change.** Each attempt is now a separate process with its own retained
evidence, guarded by `test -f … && grep -Fq …`. Interpretation is default-deny:
`NOT_READY` and `READY` both require exit-code agreement *and* zero stderr
bytes; everything else is `FAILURE`.

**Cost.** One consumed live authorization to discover; ~25 min to fix.
**Verified live:** 6× `NOT_READY` (exit 1, stderr 0) then `READY` (exit 0,
stderr 0).

### 2. Snapshot transport chunked; `sqlcmd -y` removed (R4G)

**Problem.** The snapshot emitted one unbounded `varchar(max)` HEX string, so
`-y 0` was needed to prevent truncation. But the observed client — sqlcmd
18.6.0002.1 Linux (ODBC) — rejects `-h` combined with `-y 0`.

**Rejected fix.** Dropping `-h` could not be *proven* safe offline: the retained
help text does not document default header behaviour, and `SET NOCOUNT ON`
suppresses row counts, not headers. Implementing it would have been a guess.

**Change.** Kept `-h -1` so header suppression stays proven by flag, and removed
the need for `-y 0` by emitting bounded `varchar(62)` HEX chunk rows between
sentinel rows. 62 is even, so a chunk boundary can never split a byte pair; each
row carries 31 bytes, and because 31 is odd, losing any chunk breaks UTF-16LE
alignment and fails closed. Verified across all 109 drop positions on a
realistic payload: 109 failed closed, 0 silently accepted.

**Also found:** the live adapter hardcoded a *second* copy of the flag list.
Fixing only the validator constant would have failed identically live and burned
another authorization. Options are now single-sourced.

**Cost.** One consumed live authorization; ~50 min including a rejected first
attempt.

### 3. Execution verifier added (MVP)

**Problem.** The first MVP dry run returned PASS on cases 06, 07, 08, 09, and 11
— ground truth BLOCK. Five false negatives, the worst possible direction for a
safety tool. Sandbox evidence was loaded but never compared against contract
expectations.

**Change.** `verifier.py` compares observed execution to declared intent: blast
radius, silent no-op, idempotency, runtime error, surviving partial commit, and
failed postconditions.

**Effect.** 7/12 → **12/12** deterministic agreement.

### 4. Freeze guard transitioned rather than deleted (Stage 060)

The draft validator asserted `evals/frozen must not exist` and blocked the
freeze. Rather than delete a working integrity control, it was transitioned to
require the frozen corpus to be **byte-identical** to the draft. Proven to fail
closed by injecting a one-line change into a frozen case (rejected, exit 1) and
restoring (pass).

### 5. Live SQL evidence committed (Stage 110)

The successful run was excluded by `**/artifacts/results/*`, so a clean clone
could not replay the metrics. Found by actually cloning and attempting the
replay rather than assuming it worked. All 1,666 files (5.6 MB) are now
committed, with `.gitattributes` marking them `-text` so raw bytes survive
checkout — **706 hashes verified inside the clone, 0 mismatches**.

## Decisions deliberately not taken

- **Did not raise `max_output_tokens` after the baseline truncated 44% of the
  time.** It is a locked parameter; changing it would require an amendment and a
  complete fresh evaluation. The truncation is reported as a measured property
  of the locked baseline instead.
- **Did not salvage partial JSON or re-prompt.** Semantic retries stay at 0.
- **Did not install a third-party SQL parser.** A new dependency late in the
  project was a reproducibility risk for a bounded T-SQL subset.
- **Did not re-run containers for the evaluation.** The evidence already existed
  under human authorization; re-running would consume another for no new
  information.
- **Did not build** corrected-script generation, confidence scores, additional
  agents, a UI, or a middle baseline. All were out of scope.

## Measured cost

| Item | Value |
|---|---|
| Model calls | 72 (36 baseline + 36 ProdGuard) |
| Tokens | 76,974 in / 34,826 out |
| Baseline output tokens | 31,677 (16 responses truncated at the 1200 ceiling) |
| ProdGuard output tokens | 3,149 (0 truncated) |
| Live SQL runtime | 411.8 s for 9 cases × 2 runs |
| REPLAY runtime | 255 ms, $0.00 |
| Live containers consumed | 3 authorizations, 2 wasted on harness defects |
| Offline test suite | 136 tests |
| Human review time — baseline | 4 minutes (measured) |
| Human review time — ProdGuard | 40 seconds (measured) |

Both human times are single measurements by one reviewer on the same case, not a
timing study. They are recorded because the review burden is the thing the tool
is meant to change.
