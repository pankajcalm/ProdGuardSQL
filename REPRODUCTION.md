# Reproduction guide — ProdGuard SQL

There are **two different reproduction paths**, and they prove different things.
They are not equivalent and this guide never treats them as such.

| | **REPLAY** | **FULL** |
|---|---|---|
| What it proves | The submitted metrics follow from the committed evidence | The dynamic SQL evidence itself can be regenerated |
| Regenerates SQL evidence | **No** — reads committed evidence | **Yes** — real SQL Server execution |
| Model API calls | 0 | 72 |
| Docker required | No | Yes |
| Human approval required | No | **Yes — mandatory gate before any SQL executes** |
| Runtime | **~0.3 s** | **~16–20 min** (see breakdown) |
| Cost | **$0.00** | one model-evaluation budget (measured: 76,974 in / 34,826 out tokens over 72 calls) |

> **Replaying committed SQL evidence is NOT equivalent to regenerating it.**
> REPLAY verifies arithmetic and integrity. Only FULL re-establishes that a real
> SQL Server actually behaves as the corpus claims.

---

## Environment

| Component | Version used |
|---|---|
| OS | Windows 11 Pro 26100 |
| Python | 3.13.7 |
| openai (SDK) | 3.6.0 |
| Docker Engine | 28.3.2, context `desktop-linux` |
| SQL Server image | `mcr.microsoft.com/mssql/server@sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89` |
| SQL Server observed | 16.0.4265.3, collation `SQL_Latin1_General_CP1_CI_AS` |
| sqlcmd observed | 18.6.0002.1 Linux (ODBC) |

Only `openai` is a third-party dependency. Everything else is the standard
library — the T-SQL parser is deliberately self-contained.

---

## Path 1 — REPLAY (no API, no Docker, no approval)

Reproduces the submitted metrics exactly from committed, hash-verified evidence.

```bash
git clone <repository> ProdGuardSQL && cd ProdGuardSQL
```

```bash
python -m venv .venv && .venv/Scripts/python.exe -m pip install openai==3.6.0
```

```bash
.venv/Scripts/python.exe -B evaluation/compute_metrics.py
```

### Expected output

```text
=== BASELINE ===
  valid structured responses : 20/36
  INVALID_OUTPUT             : 16/36 (44.4%)
  STRICT critical-defect F1  : 0.6833 (min 0.625, max 0.8)
  STRICT precision           : 0.8095
  STRICT recall              : 0.5926
  STRICT disposition accuracy: 0.4445
  safe-case FP rate          : 0.4445
  [CONDITIONAL_ON_VALID_OUTPUTS] F1=0.8889 P=0.8 R=1.0 over 20 records

=== PRODGUARD ===
  valid structured responses : 36/36
  INVALID_OUTPUT             : 0/36 (0.0%)
  STRICT critical-defect F1  : 1.0 (min 1.0, max 1.0)
  STRICT precision           : 1.0
  STRICT recall              : 1.0
  STRICT disposition accuracy: 1.0
  safe-case FP rate          : 0.0
  [CONDITIONAL_ON_VALID_OUTPUTS] F1=1.0 P=1.0 R=1.0 over 36 records
```

### Verified

Performed from an actual clean clone, not asserted:

- `artifacts/results/evaluation/comparison.json` is **byte-identical** to the
  submitted file — SHA-256 `1b07d85c2ef714030ddfb914677c59ed4979ae85265507b01559140fb88c5c0e`
- **706 retained stdout/stderr hashes verified inside the clone, 0 mismatches**
  (`.gitattributes` marks the evidence path `-text`, so raw bytes survive checkout)
- Runtime **255 ms**; **0 model calls**; **$0.00**

### Deterministic pipeline alone (still no API)

Confirms parser, rules, contract checks, and the execution verifier reach the
correct disposition on all twelve cases with the analysis agent removed:

```bash
.venv/Scripts/python.exe -B -c "import sys; sys.path[:0]=['.','evaluation']; import run_prodguard as G; from prodguard import parser as P, rules as R, report as RP, verifier as V; import model_client as mc; f=mc.frozen_root(); gt={'case_01':'PASS','case_02':'PASS','case_12':'PASS'}; ok=0
for c in G.CASE_IDS:
    p=P.parse((f/'cases'/(c+'.sql')).read_text(encoding='utf-8')); ct=R.load_contract(f/'contracts'/(c+'.yaml')); req=c not in G.STATIC_ONLY; ev=G.load_sandbox_evidence(c) if req else None
    s=[x.as_dict() for x in R.evaluate(p,ct)]+[x.as_dict() for x in V.verify(ct,ev,len(p.dml_nodes()))]
    d,_=RP.decide_disposition(s,None,False,req,ev); ok+=(d==gt.get(c,'BLOCK'))
print('deterministic pipeline: %d/12 correct'%ok)"
```

Expected: `deterministic pipeline: 12/12 correct`

---

## Path 2 — FULL (regenerates the dynamic SQL evidence)

This is the only path that re-establishes the runtime evidence. It executes real
T-SQL against a real SQL Server.

### Prerequisites

- Docker Desktop running, context `desktop-linux`
- The pinned image digest above pulled locally
- `OPENAI_API_KEY` set in the environment
- **A human present to grant the execution approval**

### Step 1 — verify the frozen corpus is intact

```bash
.venv/Scripts/python.exe -B evals/draft/validation/validate_draft.py
```

Expected to include:

```text
GROUND_TRUTH_LABELS: 12 DRAFT_UNREVIEWED
FROZEN_CORPUS: FROZEN_BYTE_IDENTICAL_TO_DRAFT 53 PAYLOAD_FILES
```

### Step 2 — harness self-check (no SQL yet)

```bash
.venv/Scripts/python.exe -B evals/draft/validation/validate_runtime.py
```

Expected to include:

```text
RUNTIME_HARNESS_SELF_CHECK: PASS
LIVE_SQL_EXECUTION: REFUSED_REQUIRES_SEPARATE_HUMAN_AUTHORIZATION
DOCKER_SQL_SQLCMD_API_EXECUTION: NOT_INVOKED
```

### Step 3 — HUMAN APPROVAL GATE (mandatory)

The live harness refuses to run unless a human sets the non-secret process
checkpoint. This is a deliberate gate, not a formality: it is the human approval
required before any consequential SQL execution.

Verified from the clean clone — running the live entry point without the
checkpoint returns, and starts no container:

```json
{"status":"BLOCKED","failure_classification":"AUTHORIZATION_REQUIRED",
 "adapter_constructed":false,
 "authorization":{"status":"ABSENT","is_security_credential":false,
                  "identity_verified":false,
                  "variable_name":"PRODGUARD_CORPUS_EXECUTION_APPROVED"}}
```

The operator must review what is about to happen — the commit under test, the
Docker context, the pinned image digest, the nine case IDs, and the isolation
controls — and then, for that single attempt only:

```bash
PRODGUARD_CORPUS_EXECUTION_APPROVED=R4D .venv/Scripts/python.exe -B evals/draft/validation/validate_runtime_live.py
```

The checkpoint is a process-level approval marker. It is **not** a credential and
**not** an identity, it is removed from the environment afterwards, and it
authorises **exactly one** disposable container.

### Step 4 — what Step 3 actually does

For each of the nine SQL-backed cases (01, 02, 06, 07, 08, 09, 10, 11, 12):

1. verify repository and corpus hashes
2. verify Docker context and pinned image digest
3. start exactly one isolated container — `network=none`, no published ports,
   no host mounts, no persistent volume, `restart=no`
4. poll readiness, prove sqlcmd identity, authenticate
5. per case: reset isolated state → install shared schema → install committed
   seed → run every precondition → **capture pre-state**
6. **execute the first run exactly as committed** → capture first post-state →
   run postconditions → **produce first state diff**
7. **execute an identical second run** → capture second state → **idempotency
   result**
8. write the per-case runtime validation record
9. cleanup in `finally` and verify zero residue

Cases 03, 04, 05 are static-only and are deliberately **not** executed.

Expected: 9 MATCHED, 0 MISMATCHED, 0 BLOCKED_BY_INFRASTRUCTURE, cleanup PASS,
residue PASS.

Runtime: **~7 minutes** (measured 411.8 s).

### Step 5 — regenerate the comparison

```bash
.venv/Scripts/python.exe -B evaluation/run_baseline.py
```
```bash
.venv/Scripts/python.exe -B evaluation/run_prodguard.py
```
```bash
.venv/Scripts/python.exe -B evaluation/compute_metrics.py
```

Runtime: baseline ~8 min (measured 09:47->09:55 UTC), ProdGuard ~1.5 min
(measured 86.1 s), metrics <1 s. 72 model calls.

### FULL runtime and cost breakdown

| Step | Runtime | Model calls |
|---|---|---|
| Corpus + harness validation | ~20 s | 0 |
| Live SQL sandbox (9 cases × 2 runs) | ~7 min | 0 |
| Baseline N=3 | ~8 min (measured) | 36 |
| ProdGuard N=3 | 86.1 s (measured) | 36 |
| Metrics | <1 s | 0 |
| **Total** | **~16–20 min** | **72** |

Measured token usage: baseline 41,064 in / 31,677 out; ProdGuard 35,910 in /
3,149 out; total 76,974 in / 34,826 out.

### Expected variation

The model is called with `reasoning_effort: medium` and no fixed seed, and the
provider exposes no dated model snapshot. Exact per-case model text will vary
between runs. The deterministic components — parser, rules, contract checks, and
the execution verifier — are fully reproducible, and the SQL Server observations
are deterministic given the frozen seeds.

---

## Locked parameters

Changing any of these requires a numbered amendment **and a complete fresh
evaluation**, not a partial rerun.

```yaml
provider: OpenAI
api: Responses API
model: gpt-5.6-terra
reasoning_effort: medium
temperature: omitted
max_output_tokens: 1200
transport_retries: 1
semantic_retries: 0
evaluation_runs: 3
maximum_model_calls_per_system_per_case_per_run: 1
```

---

## Scope of the result

**ProdGuard achieved F1 1.0 on the frozen 12-case evaluation corpus.**

That statement is bounded and should not be generalised:

- It is 12 cases, not a representative sample of production T-SQL.
- It does not mean 100% real-world accuracy, and it does not mean the tool is
  universally correct.
- The corpus was authored to exercise a specific taxonomy; a perfect score means
  no mistakes **on these twelve cases**.
- Nine of the twelve are corroborated by real execution evidence; three are
  static-only.
- The label review was an independent-model review, not a human review — see
  `evals/frozen/LABEL_REVIEW.md`, which states that substitution and its
  weaknesses plainly.
