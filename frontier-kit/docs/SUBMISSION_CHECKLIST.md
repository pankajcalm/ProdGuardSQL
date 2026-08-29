# Submission checklist

**Deadline: Mon Aug 31, 18:00 UTC.** Checkpoint: Sun Aug 30, 23:59 UTC.
A valid submission must be timely, complete, original, policy compliant, and
reproducible.

## The four required items — all four, or the entry is invalid

### 1. Complete solution code + Improvement Changelog
- [ ] Full project, everything required to run it
- [ ] **The instructions that shape each agent** are committed (`prompts/*.md`)
- [ ] README introduces the **intended user**, their **current bottleneck**, and **why solving it is valuable**
- [ ] Improvement Changelog is **clearly labelled**, with an entry for **every meaningful iteration**
- [ ] Each entry is **connected to the evidence** that guided the next decision
- [ ] Closes with the **main failure mode**
- [ ] Closes with **your hot take**

### 2. Reproduction guide
- [ ] Written for a **clean environment**
- [ ] Exact commands for **the solution**, **the baseline**, and **the evaluation** (all three)
- [ ] States **which data is required**
- [ ] States **what output to expect** (real pasted output, not a placeholder)
- [ ] **Versions** listed
- [ ] **Approximate runtime and cost** listed

### 3. Solution video (≤ 5:00)
- [ ] Opens with problem + simple baseline
- [ ] Shows **one realistic execution start to finish**
- [ ] Shows the final comparison
- [ ] Briefly explains the changelog
- [ ] Highlights **the change that contributed most**
- [ ] Names **one experiment you removed**

### 4. Agent trajectories
- [ ] Representative trajectories for **every agent you used** — including the coding agents you used to *build* this, not just the ones inside it
- [ ] Readable **from the agent instructions through to the final result**
- [ ] Shows what the agent did **and how its tools responded**
- [ ] Captures **the feedback that shaped its next step**
- [ ] Captures **retries** and **human checkpoints**

## Rule Book compliance

- [ ] **R2** — `docs/PRIOR_ART.md` states what existed before vs what you added
- [ ] **R3** — every tool used per its licence and service terms
- [ ] **R4** — consequential actions sandboxed/simulated, human approval before execution
- [ ] **R5** — a qualified human reviewer is part of anything that could significantly affect someone
- [ ] **R6** — legal and ethical use case, people and data treated responsibly
- [ ] **R7** — public, synthetic, or approved anonymous data only
- [ ] **R8** — no credentials or private information anywhere in the submission
- [ ] **R9** — every claim about results connects to submitted evidence
- [ ] **R10** — judges can run the project and reproduce the main result

## Mandatory design rule

- [ ] Both a **baseline** and an **advanced** solution are present
- [ ] The advanced solution shows a **meaningful** improvement in capability,
      reliability, efficiency, coverage, or engineering quality
- [ ] The improvement is **not cosmetic**, and is backed by a regenerable number
- [ ] Language and runtime are within the constraints in the **final problem PDF**

## Rubric self-score

Score honestly out of 5. Anything below 3 gets an hour.

| Criterion | Weight | Score | Evidence I'd point a judge to |
| --- | ---: | ---: | --- |
| Agent solution & engineering | 30% | /5 | |
| End-to-end quality | 20% | /5 | |
| Problem & user value | 15% | /5 | |
| Measured improvement | 15% | /5 | |
| Reproducibility | 15% | /5 | |
| Failure insights | 5% | /5 | |

**Tie-breaks in order:** agent solution & engineering → reproducibility →
measured improvement → end-to-end quality → panel review. The top two are
earned by discipline rather than insight. Spend your last hours there.

## Final gate: the cold-clone test

The highest-value thirty minutes of the whole weekend:

```bash
cd /tmp && rm -rf coldclone \
  && git clone <your-repo> coldclone \
  && cd coldclone && make repro
```

- [ ] Cold clone reproduces the numbers in the write-up
- [ ] `.env` is not committed
- [ ] `grep -ri "sk-\|api_key\|password\|token" artifacts/ ` returns nothing real
- [ ] README readable in under 60 seconds
- [ ] Participation Agreement understood: **micro1 owns submissions and may use them for AI model training and evaluation**
