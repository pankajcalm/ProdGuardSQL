# ProdGuard SQL — Implementation Handoff

# READY FOR LOCAL PREFLIGHT

**Governing specification:** `PRODGUARD_SPEC_V2_FINAL.md`
**Implementation state:** no detectors, no implementation code, no frozen cases created.
**Prepared:** Sat 29 Aug 2026. **Deadline:** Mon 31 Aug, 18:00 UTC.

---

## 1. What this handoff means

The specification is final. Nothing in it may be reinterpreted during
implementation without an explicit amendment.

**Three things must resolve before the frozen commit, and none can be resolved
from this chat session** — they require the local Windows environment.

| Blocker | Why it cannot be resolved here | Resolves at |
| --- | --- | --- |
| Docker daemon state | This session's shell is an isolated Linux sandbox, not the target machine. `sqllocaldb` does not exist here | Step P1 |
| API access and model identity | A Claude Chat subscription does not imply Claude API access — separate products, separate billing (§9.1) | Step P2 |
| Independent label reviewer | Requires a second qualified human, or a documented substitution | Step P4 |

---

## 2. Preflight — Step P1: container and database state

Run in the target environment. **Record verbatim output**; do not summarise.

```
docker version
docker info --format "{{.ServerVersion}}"
sqllocaldb info
```

Record into `docs/PREFLIGHT.md`:

- [ ] Docker CLI version
- [ ] Docker daemon/server version (a CLI without a running daemon is not a healthy Docker)
- [ ] WSL2 backend state
- [ ] LocalDB instances present
- [ ] Available RAM and free disk (SQL Server 2022 image is ~1.5 GB, needs ~2 GB RAM)

### Decision rule

| Outcome | Consequence |
| --- | --- |
| Docker daemon healthy | **SQL Server 2022 in Docker is the official sandbox.** Proceed as specified |
| Docker CLI present, daemon not running | Start Docker Desktop, re-run, re-record. Do not proceed on an unhealthy daemon |
| Docker unavailable, LocalDB present | Sandbox becomes LocalDB. **§6 must be amended** — judge reproducibility is materially weaker and the repro guide must say so plainly |
| Neither available | **Stop.** The execution-dependent half of the project (cases B1–B6, D1 — seven of twelve) cannot run. Escalate before proceeding |

### Image pull (only after a healthy daemon)

```
docker pull mcr.microsoft.com/mssql/server:2022-latest
```

Record the resolved image **digest**, not just the tag. The repro guide pins the
digest.

---

## 3. Preflight — Step P2: API access and model identity

**Verify with an actual authenticated call.** A subscription is not access.

Record into `docs/PREFLIGHT.md`:

- [ ] Provider and authentication method confirmed working
- [ ] Exact model string
- [ ] Dated model snapshot (not a floating alias)
- [ ] Published per-1k input and output rates
- [ ] Credit or quota available, and whether it covers `12 cases x 2 systems x 3 runs` plus development

### Fills these `TODO`s in §9

| Field | Value |
| --- | --- |
| Model | |
| Model version / snapshot | |
| Max tokens | |
| Max retries | |
| `RATE_IN` / `RATE_OUT` | |

### If API access cannot be established

Fall back to a local model. Record its exact version identically. **Report the
weaker result honestly rather than working around it** — a documented constraint
is a finding; an undocumented one is a defect.

---

## 4. Preflight — Step P3: budget check

`12 cases x 2 systems x 3 runs = 72 evaluation calls`, plus development
iterations. Estimate before committing to a model.

- [ ] Estimated total token spend for a full `make eval-full`
- [ ] Estimated development spend
- [ ] Confirm the budget covers at least three full evaluation runs (you will
      need to re-run after fixing things)

---

## 5. Preflight — Step P4: label reviewer

- [ ] Second qualified human reviewer identified, **or**
- [ ] Substitution documented: independent-model review, with its weakness stated
      plainly and no wording implying a human reviewed the labels

---

## 6. Gate sequence

**Implementation is blocked until step 5 completes and the commit hash is reported.**

| # | Step | Output | State |
| --- | --- | --- | --- |
| 1 | Specification finalised | `PRODGUARD_SPEC_V2_FINAL.md` | **DONE** |
| 2 | Local preflight P1–P4 | `docs/PREFLIGHT.md` | **NEXT** |
| 3 | Create 12 scripts, fixtures, contracts, frozen labels | `evals/frozen/` | Blocked by 2 |
| 4 | Independent label review | `evals/frozen/LABEL_REVIEW.md` | Blocked by 3 |
| 5 | Git-commit frozen evaluation set | **Commit hash** | Blocked by 4 |
| 6 | Implementation begins | — | Blocked by 5 |

### Frozen commit — definition of done

The commit must contain, and nothing may be altered afterwards:

- [ ] 12 T-SQL scripts (`evals/frozen/cases/case_NN.sql`)
- [ ] 12 deployment contracts (`evals/frozen/contracts/case_NN.yaml`)
- [ ] Schema definition and synthetic seed fixtures, plus the generator that produced them
- [ ] Ground-truth labels: per case, the disposition and every critical defect instance
- [ ] `LABEL_REVIEW.md`
- [ ] `prompts/baseline.md` — exact baseline prompt, including contract-as-text
- [ ] Baseline parameters from P2 (model, snapshot, temperature, max tokens, max retries)

**Commit message must state that no detector exists at this commit.** That claim
is verifiable from the tree and is the evidence that the evaluation was not
tuned to the implementation.

---

## 7. Blocked from implementation

Baseline runner · parser · deterministic rules · analysis agent · sandbox
executor · verifier · report generator · corrected-script generation.

## 8. Not blocked

Repository scaffolding, Makefile targets, CI configuration, and the
documentation templates in `frontier-kit/` — none encode case-specific or
detector-specific logic. `frontier-kit/docs/PRIOR_ART.md` must declare that
scaffolding as pre-existing (Rule Book 2).

---

## 9. Risk register

| # | Risk | Impact | Mitigation |
| --- | --- | --- | --- |
| R1 | Docker daemon unhealthy or absent | Seven of twelve cases cannot be evaluated | P1 decision rule; escalate rather than substitute silently |
| R2 | No API access despite subscription | No agent; baseline and ProdGuard both unrunnable | P2 verifies by authenticated call; local-model fallback |
| R3 | Baseline performs better than expected once given the contract | Improvement gap narrows | Report as a finding (§9.4). **Never alter cases after the frozen commit** |
| R4 | Schedule overrun | Deliverables incomplete; entry invalid | Corrected-script generation is already stretch; cut it first |
| R5 | LLM non-determinism | Reproducibility score suffers | Temperature 0, pinned snapshot, N=3 with reported spread |
| R6 | No second human reviewer | Weaker integrity evidence | P4 substitution, documented honestly |

**R3 is the one to watch.** Correction B deliberately gives the baseline the
deployment contract, which strengthens it. That is the correct experimental
choice and it may compress the headline gap. A compressed but honest gap is
worth more than an inflated one, and the finding itself is publishable material
for the changelog and hot take.

---

## 10. Submission deliverables still outstanding

Tracked against the four required items in
`frontier-kit/docs/SUBMISSION_CHECKLIST.md`:

- [ ] Solution code + Improvement Changelog (prescribed table structure)
- [ ] Reproduction guide (clean environment, three command sets, versions, runtime, cost)
- [ ] Solution video, 5:00 max, in the brief's beat order
- [ ] Agent trajectories — **including build-time coding-agent transcripts**, not
      only the agents inside the solution

**Start exporting build-time agent transcripts now.** They cannot be
reconstructed after the fact, and deliverable #4 requires trajectories for every
agent used.

---

## 11. Handoff statement

> Specification V2 FINAL is complete and internally consistent. Twelve
> corrections from review round one and four from round two are incorporated.
> Two parser findings are binding MVP requirements (§8.1, §8.2).
>
> No detectors, implementation code, or frozen evaluation cases have been
> created.
>
> **Next action: local preflight P1–P4. Report daemon state, model identity, and
> the frozen commit hash before implementation begins.**

**STATUS: READY FOR LOCAL PREFLIGHT**
