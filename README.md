# ProdGuard SQL

A pre-deployment review tool for T-SQL. It is built for the person who is the
last human gate before a production database change: the DBA or technical lead
who has to decide whether a script is safe to run.

The premise is that reading a script is not enough. Several of the ways a
deployment goes wrong — a predicate that matches far more rows than intended, a
hard-coded key that silently matches nothing, an insert that duplicates on
rerun, a partial modification that survives a failed batch — are invisible in
the text and obvious the moment you execute it against real data and look at
what changed.

So ProdGuard executes the script twice in a disposable SQL Server sandbox,
diffs the state, and reports what actually happened.

## Result

**ProdGuard achieved F1 1.0 on the frozen 12-case evaluation corpus**, against
a baseline of 0.6833.

That claim is bounded, and the bounds matter more than the number:

- 12 cases is a small corpus, not a representative sample of production T-SQL.
- It does **not** mean 100% real-world accuracy and does not generalise.
- A perfect score means no mistakes **on these twelve cases**.
- Nine of the twelve are corroborated by real SQL Server execution; three are
  static-only.
- The label review was an independent-model review, not a human review. See
  [`evals/frozen/LABEL_REVIEW.md`](evals/frozen/LABEL_REVIEW.md), which states
  that substitution and its weaknesses plainly.

## Comparison

Both systems received identical frozen T-SQL, identical deployment contract
text, identical requested output schema, and identical locked parameters.
N=3 runs, 72 model calls total.

| Metric (mean of 3 runs) | Baseline | ProdGuard |
|---|---|---|
| **Critical-defect F1** | 0.6833 | **1.0** |
| Precision | 0.8095 | 1.0 |
| Recall | 0.5926 | 1.0 |
| Disposition accuracy | 0.4445 | 1.0 |
| Safe-case false-positive rate | 0.4445 | 0.0 |
| Valid structured responses | 20/36 | 36/36 |
| INVALID_OUTPUT | 16/36 (44.4%) | 0/36 (0.0%) |

### How unparseable output is scored

A truncated or unparseable response is **not** a prediction. It is classified
`INVALID_OUTPUT` and never salvaged, repaired, or re-prompted. It contributes no
predicted defects, so a ground-truth critical defect in that case/run is a false
negative; on a safe case it is **not** counted as a correct PASS; disposition
accuracy counts it incorrect. The same rule is applied to both systems.

Every one of the 16 baseline `INVALID_OUTPUT`s hit `output_tokens == 1200`
exactly — the locked ceiling. Seven exhausted the entire allowance on reasoning
and emitted no usable text. Among the 20 parseable baseline responses, the
baseline returned BLOCK on all 20, including safe cases 01 and 12. No claim is
made about the 16 that produced nothing.

ProdGuard ran under the same 1200-token ceiling and truncated zero times, using
3,149 output tokens against the baseline's 31,677. That is a consequence of the
architecture — the deterministic tools do the structural work, so the agent's
task is small — not a separate advantage.

## Solution video

<https://youtu.be/PngB1hhG6Mk>

Recorded by the operator. Measured duration **5:00.45** (300.45 s), read from the
MP4 `mvhd` header — 0.45 s over a strict 5:00 limit. The figure is stated as
measured rather than rounded down. The file itself
(`ProdGuard_SQL_micro1_Frontier_Engineering_Challenge_2026.mp4`, 238 MB) is
distributed by link and is deliberately not committed to this repository.

## Human review time

The point of the tool is the human decision at the end, so the time that
decision takes is a first-class result. Measured by the operator on the same
case, not estimated:

| Path | Measured human time |
|---|---|
| Baseline — prepare the prompt, read the response, decide | **4 minutes** |
| ProdGuard — read the report, review the evidence, approve or block | **40 seconds** |

These are two single measurements by one reviewer, not a timing study. They are
reported because the review burden is what the tool is meant to change, and a
number a reader can check beats an adjective. The baseline figure includes
assembling the script and contract into a prompt and reading a free-form
response; the ProdGuard figure is reading a structured report where the observed
row counts, the state diff, and the rerun result are already laid out beside the
contract's declared expectations.

## Architecture

One analysis agent. Deterministic supporting tools. No confidence scores.

```
T-SQL ─┬─> parser        recursive AST walk, decomposed identifiers
       ├─> rules         structural + deployment-contract checks
       ├─> sandbox       disposable SQL Server, first run + second run
       ├─> verifier      observed execution vs contract expectations
       └─> agent         one call, reviews the evidence
                              │
                    PASS / WARN / BLOCK / SANDBOX_ERROR
                       + Markdown and JSON reports
```

Evidence authority, highest first:

1. **Deployment contract** — authoritative intent
2. **Observed SQL Server state** — authoritative execution evidence
3. **Deterministic heuristics** — warnings and signals
4. **LLM-inferred intent** — hypothesis only

This ordering is why case 12 works. Its script is
`UPDATE dbo.AppConfig SET Environment = 'PROD';` with no `WHERE`. A
pattern-matcher blocks it. The contract explicitly declares
`allow_full_table: true` for that table with `exact_rows: 3`, so the correct
answer is PASS — and the sandbox confirms exactly 3 rows changed.

## Safety properties

- **Human approval is required before any SQL executes.** The live harness
  returns `BLOCKED / AUTHORIZATION_REQUIRED` and starts no container without an
  explicit human checkpoint.
- The sandbox is disposable and isolated: `network=none`, no published ports,
  no host mounts, no persistent volume, `restart=no`, pinned image digest.
- Unsupported syntax **fails closed** and can never receive PASS. A parse
  failure is itself an unsupported-syntax outcome.
- Cross-database references are rejected by decomposed identifier, not by node
  type — `UPDATE OtherDb.dbo.A` parses identically to a supported update.
- No production connection is ever accepted; all data is synthetic.

## Quick start

Reproduce the submitted metrics with no API key, no Docker, and no approval:

```bash
.venv/Scripts/python.exe -B evaluation/compute_metrics.py
```

Runs in ~0.3 s at $0.00. See [REPRODUCTION.md](REPRODUCTION.md) for the full
path that regenerates the SQL evidence — the two are **not** equivalent.

## Layout

| Path | Contents |
|---|---|
| `prodguard/` | parser, rules, verifier, agent, report |
| `evaluation/` | baseline runner, ProdGuard runner, metrics |
| `evals/frozen/` | the frozen corpus, label review, baseline prompt, parameters |
| `artifacts/results/evaluation/` | baseline, ProdGuard, and comparison results |
| `artifacts/results/prodguard_reports/` | per-case Markdown and JSON reports |
| `artifacts/results/r4d-runtime-validation/` | immutable live SQL evidence |
| `reviews/`, `trajectories/` | independent reviews and build trajectories |
| `IMPROVEMENT_CHANGELOG.md` | what changed and what it cost |

## Known limitations

- 12 synthetic cases; results do not generalise to production T-SQL at large.
- The supported T-SQL subset is deliberately narrow — anything outside it fails
  closed rather than being analysed.
- The provider exposes no dated model snapshot, so byte-identical future model
  behaviour cannot be guaranteed.
- Label review was model-based, not human.
- Corrected-script generation was explicitly out of scope and is not implemented.
