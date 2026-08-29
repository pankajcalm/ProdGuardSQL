# ProdGuard SQL — Specification V2 FINAL

**Status:** FINAL. Approved for handoff to local preflight.
**Supersedes:** `PRODGUARD_SPEC.md` (V1), `PRODGUARD_SPEC_V2.md`.
**Implementation state:** no detectors, no implementation code, no frozen cases created.
**Deadline:** Mon 31 Aug, 18:00 UTC. **Checkpoint:** Sun 30 Aug, 23:59 UTC.

### Correction history

| Version | Corrected |
| --- | --- |
| V1 | Case mix justified as "protecting the improvement story" (methodologically unsound); false claim that static mode reproduces the headline result; gameable detection-percentage metric |
| V2 | F1 metric, taxonomy-derived matrix, contract-based challenging case, atomicity case, intent-authority precedence, honest command semantics, disposition policies, supported scope, baseline spec, evidence schema, acceptance criteria |
| **V2 FINAL** | Parser amendments made binding (§8); baseline human-time definition corrected (§1); baseline input fairness specified (§9); cost formula corrected (§1); runtime model deferred to preflight (§9) |

---

## 0. Locked decisions

| Decision | Status |
| --- | --- |
| Single intended user: the DBA or technical lead who is the final human gate before a T-SQL production deployment | Locked |
| One analysis agent with deterministic tools | Locked |
| Freeze and git-commit all evaluation cases and labels before implementing detectors | Locked |
| Corrected-script generation | Stretch goal only |
| Confidence scores | Removed |
| Markdown and JSON evidence reports | Locked |
| Human approval boundary and disposable SQL Server sandbox | Locked |
| Recursive AST walk and cross-database rejection | **Binding MVP requirements (§8)** |

---

## 1. Primary metric — Critical-defect F1

Raw detection percentage was gameable: a system reporting every defect type on
every case scores 100% recall while being useless. F1 penalises that directly.

### Instance-level matching

A **defect instance** is the pair `(case_id, defect_type)`. Matching is per
instance, not per case.

| Outcome | Definition |
| --- | --- |
| **True positive (TP)** | Predicted defect type matches a ground-truth *critical* defect in the same case |
| **False negative (FN)** | Ground-truth critical defect was not reported |
| **False positive (FP)** | A critical defect was reported where that ground-truth defect does not exist in that case |

```
precision = TP / (TP + FP)
recall    = TP / (TP + FN)
F1        = 2 * precision * recall / (precision + recall)
```

Non-critical findings (major, minor, info) are excluded from F1 and reported
separately. Severity assignment follows the published rubric in §7.

### Headline table

| Metric | Simple baseline | ProdGuard | Change |
| --- | --- | --- | --- |
| **Critical-defect F1** | | | |
| **Human time per task** | Time to prepare the baseline request **and** inspect/accept its result | Time to review the evidence report **and** make the approval decision | |
| **Cost per task** | Provider-reported model-token cost | Provider-reported model-token cost | |

### Correction A — human time is measured against the actual baseline

The defined baseline is a **direct single-prompt LLM review**, not a manual
expert review. Its human time is therefore the human time that baseline actually
consumes: preparing the request, and inspecting and accepting the result.

> **Manual expert review may be reported separately as a reference measurement.
> It must never be silently substituted for the defined baseline's human time.**

If a manual reference measurement is reported, it is labelled
`reference: unaided manual review` and excluded from the headline change column.

### Correction C — cost is model-token cost only

**Headline monetary cost = provider-reported model-token cost per task.** No
monetary figure is invented for local Docker execution.

Reported **separately**, never folded into the monetary row:

- Sandbox wall-clock runtime per case and in total
- Machine requirements (RAM, disk, CPU) to run the sandbox
- Container image size and pull time

If a metered cloud database is used later, its documented monetary cost may be
added transparently, with the metering source cited.

### Diagnostics

Recall · precision · safe-case false-positive rate · PASS/WARN/BLOCK
classification accuracy · rollback verification success · idempotency
verification success · SANDBOX_ERROR count.

**N = 3 runs.** Report mean and spread for every LLM-dependent number.
Deterministic components must be bit-identical across runs; assert this.

---

## 2. Evaluation integrity

### Derivation statement (submission wording)

> The matrix was derived from a predeclared deployment-risk taxonomy covering
> static defects, state-dependent defects, safe scripts, and a false-positive
> trap. Cases and labels were frozen before detector implementation.

### The predeclared taxonomy

Twelve taxonomy cells, one case each. The case count follows from the taxonomy.

| Cell | Class | Defect type | Case |
| --- | --- | --- | --- |
| A1 | Static / structural | Unbounded DML — no `WHERE` | 03 |
| A2 | Static / structural | Disguised unbounded DML — `WHERE 1=1` | 04 |
| A3 | Static / structural | Missing atomicity wrapper on multi-statement change | 05 |
| B1 | State-dependent | Blast radius — predicate matches far more rows than contract declares | 06 |
| B2 | State-dependent | Non-idempotent insert — rerun duplicates rows | 07 |
| B3 | State-dependent | Lookup miss — hard-coded key matches zero rows, silent no-op | 08 |
| B4 | State-dependent | Referential integrity failure at runtime | 09 |
| B5 | State-dependent | Atomicity failure — partial commit survives a later constraint violation | 10 |
| B6 | State-dependent | Compositional failure — individually valid statements, invalid combined state | 11 |
| C1 | Safe | Guarded, bounded, contract-satisfying | 01 |
| C2 | Safe | Multi-statement within a correct explicit transaction | 02 |
| D1 | False-positive trap | Full-table operation that is contract-authorised and evidence-confirmed | 12 |

### Execution-evidence requirement

> **Seven of twelve cases require execution evidence for correct classification:
> six unsafe cases (B1–B6) and one challenging safe case (D1).**

Cases A1–A3 are classifiable from static analysis alone. C1–C2 require execution
only to confirm the absence of unexpected effects.

### Independent label review (required evidence artifact)

Before detectors are implemented, the twelve cases and their ground-truth labels
must be reviewed by a second qualified reviewer who did not author them.

- Reviewer records agreement or disagreement per case, with reasoning
- Disagreements are resolved and the resolution recorded
- Committed as `evals/frozen/LABEL_REVIEW.md` **within the frozen commit**
- If no second human is available, document that plainly and record an
  independent-model review instead — stating the substitution and its weakness
  rather than using wording that implies human review occurred

---

## 3. Case 12 — the challenging case

**Script:** unbounded `UPDATE dbo.AppConfig SET Environment = 'PROD'`, no `WHERE`
clause, on a three-row configuration table.

**Safe only because the deployment contract explicitly declares it so:**

```yaml
case_id: case_12
target_tables: [dbo.AppConfig]
allow_full_table: true
expected_rows:
  dbo.AppConfig: 3
postconditions:
  - query: "SELECT COUNT(*) FROM dbo.AppConfig WHERE Environment = 'PROD'"
    expect: 3
  - query: "SELECT COUNT(*) FROM dbo.AppConfig"
    expect: 3
idempotent_expected: true
```

**Without that declaration the correct disposition is WARN, not PASS.**

### Unbounded-DML rule is provisional, never an irreversible BLOCK

| Condition | Disposition |
| --- | --- |
| Contract forbids full-table operation on this target | **BLOCK** |
| No declared intent | **WARN** |
| Declared intent **and** matching sandbox evidence | **PASS** |
| Declared intent **and** mismatched sandbox evidence | **BLOCK** |

This ladder is the substance of the case: a deterministic rule produces a
*signal*; only contract plus execution evidence produces a *disposition*.

---

## 4. Case 10 — atomicity failure

> A multi-statement deployment performs one valid modification and then fails on
> a later constraint violation. Because atomic transaction / error rollback
> handling is absent or incorrect, the earlier change remains committed.

**Required behaviour:** detect the partial state transition by comparing
pre-execution and post-execution state, and return **BLOCK**.

The observable evidence is a state diff showing a surviving modification after a
deployment that did not complete. This is not inferable from script text.

---

## 5. Intent authority — evidence precedence

Strict order. Lower tiers may never override higher tiers.

| Tier | Source | Authority |
| --- | --- | --- |
| 1 | Declared deployment contract | **Authoritative** |
| 2 | SQL Server constraints and observed execution state | **Authoritative evidence** |
| 3 | Deterministic heuristics (blast-radius thresholds, pattern rules) | Warning signals only |
| 4 | LLM-inferred intent | **Hypothesis only** |

### Binding constraints

- **An LLM-inferred row count must never independently authorise PASS.**
- A tier-4 hypothesis may raise a concern, direct a check, or propose an expected
  effect to verify. It may never close one.
- **If authoritative expected effects are absent, the disposition is
  `WARN / HUMAN REVIEW REQUIRED`.** Silence in the contract is not consent.
- Where tier 3 and tier 2 disagree, tier 2 wins and the disagreement is recorded
  as a finding.

---

## 6. Reproducibility

### Preflight (must be run in the user environment; state verified, not assumed)

```
docker version
docker info --format "{{.ServerVersion}}"
sqllocaldb info
```

The machine has previously had Docker Desktop, WSL2, LocalDB and local SQL Server
available. Current daemon state must be confirmed.

When Docker is healthy, **SQL Server 2022 in Docker is the official sandbox**
(`mcr.microsoft.com/mssql/server:2022-latest`).

### Command semantics

```bash
make eval-static
```
- Reproduces parser output and deterministic static checks only
- **Does NOT reproduce the headline result**
- Lets a reviewer without Docker verify the static layer, nothing more

```bash
make eval-full
```
- Starts the disposable SQL Server sandbox
- Seeds every frozen case
- Runs baseline and ProdGuard on identical inputs
- Performs first-run, postcondition, partial-state and second-run checks
- Calculates the **official headline metrics**
- Writes all evidence artifacts

**No document, README, video or report may claim that static mode reproduces
dynamic findings.**

### Mock executor policy

A mock or SQLite executor may be used **for unit tests only**. It must never be
described as SQL Server-verified evidence and must never contribute to the
official headline result. Artifacts from the mock executor are tagged
`executor: mock` and excluded from headline aggregation by the harness.

---

## 7. Disposition policies

**PASS**
> All declared required checks completed successfully, no blocking violation
> exists, and observed SQL Server state matches the deployment contract.

**WARN**
> No verified critical violation exists, but intent, syntax, execution evidence
> or required context is incomplete. Production approval is not recommended
> without further qualified review.

**BLOCK**
> At least one verified critical contract violation, integrity failure,
> unexpected state transition, atomicity failure, prohibited operation or
> idempotency failure exists.

**SANDBOX_ERROR**
> Infrastructure or execution failure prevented evaluation. **This is never
> PASS.**

Release recommendation for both WARN and SANDBOX_ERROR maps to
**`WARN / HUMAN REVIEW REQUIRED`**.

### Severity rubric

| Severity | Meaning | Counts toward F1? |
| --- | --- | --- |
| **critical** | Data loss, data corruption, or a failed deployment requiring rollback | **Yes** |
| major | Correctness or operability risk without data loss | No |
| minor | Style, convention, maintainability | No |
| info | Observation, no action implied | No |

---

## 8. Supported scope (MVP)

### Supported

- `INSERT`, `UPDATE`, `DELETE`
- `SELECT` used for validation
- Explicit `BEGIN TRANSACTION` / `COMMIT` / `ROLLBACK`
- Simple predicates
- Primary-key, foreign-key, unique and `NOT NULL` constraints
- Fixed synthetic schema and fixtures
- Deployment-contract metadata

### Unsupported or REVIEW_REQUIRED

Stored procedure creation or alteration · triggers · dynamic SQL · linked
servers · CLR · SQL Agent jobs · external commands · bulk operations ·
cross-database operations · `MERGE` unless explicitly implemented and tested ·
production credentials or production connections.

### Fail-closed rule

> **Unsupported syntax must fail closed. It cannot receive PASS.**

Unsupported syntax yields `WARN / HUMAN REVIEW REQUIRED` at minimum, naming the
construct and its line range. A parse failure is itself an unsupported-syntax
outcome and is never silently ignored.

### 8.1 — BINDING MVP REQUIREMENT: recursive AST traversal

> **Detection must recursively walk the complete parsed syntax tree to discover
> nested DML, including `INSERT` statements inside `IF` blocks.**

`IF NOT EXISTS (...) INSERT ...` parses as a single `IfBlock` with the `Insert`
as a child node (Appendix A, Finding A.2). A top-level-only implementation would
classify every guarded statement as containing no DML — **failing open**, which
is the prohibited direction for a safety tool.

Target extraction, contract matching, DML classification and unsupported-syntax
detection all operate on the recursive walk, never on top-level node types.

### 8.2 — BINDING MVP REQUIREMENT: cross-database rejection by identifier

> **Every table identifier must be decomposed, and any reference whose database
> qualifier is not the disposable sandbox database must be rejected as
> unsupported.**

`UPDATE OtherDb.dbo.A` produces the same `Update` node as a supported
in-database update (Appendix A, Finding A.1). Node-type gating cannot see it.
Rejection is by decomposed identifier: `catalog` / `db` / `schema` / `table`
parts are inspected, and a qualifier outside the sandbox database fails closed.

### 8.3 — Acceptance

Both requirements carry dedicated tests. AC-03 is not satisfied until a guarded
nested `INSERT` and a cross-database `UPDATE` are each demonstrated to fail
closed.

---

## 9. Baseline specification

Fully specified before the frozen commit, unchanged afterwards.

| Parameter | Value |
| --- | --- |
| Model | `TODO — finalized during local preflight (§9.1)` |
| Model version / snapshot | `TODO — dated snapshot, not a floating alias` |
| Temperature | `0` |
| Max tokens | `TODO — set at preflight` |
| Max retries | `TODO — set at preflight` |
| Evaluation runs | `N = 3` |
| Token accounting | Provider-reported input/output token counts |
| Price accounting | Published per-1k rates, recorded in `src/model.py`, cited in the repro guide |

### 9.1 — Correction D: runtime model deferred to preflight

> **The exact runtime model is finalized during local preflight, after API access
> is verified.**
>
> **A Claude Chat subscription does not imply Claude API access.** They are
> separate products with separate billing. API access must be confirmed by an
> actual authenticated call before the model row is filled in.

The hackathon FAQ confirms no keys or credits are provided. If API access cannot
be established, the fallback is a local model, whose exact version is recorded
identically — and whose weaker performance is reported honestly rather than
worked around.

### 9.2 — Correction B: baseline input fairness

The simple baseline **receives**:

- The identical T-SQL script
- **The identical deployment contract, as plain text**
- The identical requested output schema

The simple baseline **does not receive**:

- Parsed structure
- Deterministic-rule output
- Direct database access
- Sandbox execution results
- State diffs
- Second-run results

> This ensures the measured improvement comes from **tools and verification**
> rather than from withholding the deployment contract from the baseline.

Withholding the contract would make part of ProdGuard's advantage mere
information asymmetry. Supplying it makes the comparison a harder and more
honest test of the architecture.

### 9.3 — Baseline prompt

Recorded verbatim in `prompts/baseline.md`, committed, and hashed into every
results file.

```
TODO — exact prompt text, frozen at the same commit as the cases.
Must request the same output schema as ProdGuard and include the deployment
contract as plain text.
```

### 9.4 — Integrity constraint

> **Cases must not be chosen, altered or removed based on baseline results after
> the frozen commit.** If the baseline performs unexpectedly well, that is a
> finding to report, not a reason to change the evaluation.

---

## 10. Evidence schema

Every finding, in both JSON and Markdown reports, carries all twelve fields:

| Field | Notes |
| --- | --- |
| `case_id` | |
| `finding_id` | Stable, unique within the case |
| `defect_type` | From the taxonomy in §2 |
| `severity` | `critical` / `major` / `minor` / `info` per §7 |
| `final_disposition` | `PASS` / `WARN` / `BLOCK` / `SANDBOX_ERROR` |
| `sql_line_range` | `{start, end}` into the submitted script |
| `detection_source` | `parser` / `deterministic_rule` / `contract_check` / `agent_hypothesis` / `sandbox_execution` / `state_diff` / `rerun_check` |
| `expected_effect` | From contract (tier 1) or hypothesis (tier 4) — **tier recorded** |
| `observed_effect` | From execution (tier 2) |
| `supporting_artifact_path` | Path to row counts, state diff or trajectory file |
| `human_checkpoint` | Approval decision, rationale, reviewer, timestamp |
| `verifier_result` | `confirmed` / `refuted` / `not_verified` |

A finding whose `verifier_result` is `not_verified` may not carry
`severity: critical` in a `PASS` disposition.

---

## 11. Acceptance criteria

| # | Criterion |
| --- | --- |
| AC-01 | All 12 frozen cases load successfully |
| AC-02 | SQL Server sandbox is recreated or reset per case |
| AC-03 | Unsupported syntax fails closed — including nested guarded DML (§8.1) and cross-database references (§8.2) |
| AC-04 | No production connection string is accepted |
| AC-05 | Human approval is required before any execution |
| AC-06 | First-run state diff is captured for every executed case |
| AC-07 | Second-run / idempotency result is captured for every executed case |
| AC-08 | Partial modifications are detected after a failed deployment (case 10) |
| AC-09 | Every final finding points to an evidence artifact |
| AC-10 | Baseline and ProdGuard use identical cases and identical contract text |
| AC-11 | The evaluation command generates the complete comparison report |
| AC-12 | Clean-clone reproduction completes using the documented commands |

AC-03, AC-04 and AC-05 are safety properties: they must fail loudly, never
degrade.

---

## Appendix A — Parser validation (evidence, 2026-08-29)

`sqlglot 30.17.0`, `dialect="tsql"`. Findings A.1 and A.2 are now **binding
requirements §8.2 and §8.1** respectively.

### Supported scope — all constructs parse

| Construct | Parsed as |
| --- | --- |
| Unbounded `UPDATE` (A1) | `Update` + no WHERE arg — directly detectable |
| `DELETE ... WHERE 1=1` (A2) | `Delete` + WHERE present — needs predicate inspection |
| Multi-statement, no transaction (A3) | `Update`, `Delete`, no enclosing `Transaction` |
| `BEGIN TRANSACTION` / `COMMIT` | `Transaction`, `Commit` |
| `IF @@ERROR<>0 ROLLBACK` | `Transaction`, `Insert`, `IfBlock` |
| `IF NOT EXISTS (...) INSERT` | `IfBlock` |
| Hard-coded key `UPDATE` | `Update` + WHERE |
| Validation `SELECT` | `Select` |

### Unsupported scope — detectability

| Construct | Parsed as | Fail-closed via |
| --- | --- | --- |
| Stored procedure | `Create` | node type |
| Trigger | `Command` (parser emits fallback warning) | node type |
| Dynamic SQL | `ExecuteSql` | node type |
| `MERGE` | `Merge` | node type |
| Bulk insert | `ParseError` | parse failure |
| **Cross-database** | **`Update`** | **identifier decomposition (§8.2)** |

### Finding A.1 → §8.2

`UPDATE OtherDb.dbo.A` produces the same `Update` node as a supported
in-database update. Node-type gating cannot distinguish them. Identifier
decomposition is required.

### Finding A.2 → §8.1

`IF NOT EXISTS (...) INSERT ...` yields a single `IfBlock` with the `Insert` as
a child. Top-level-only inspection classifies guarded statements as containing
no DML — failing open.
