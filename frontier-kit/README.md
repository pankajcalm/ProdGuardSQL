# frontier-kit

Scaffolding for the **micro1 Frontier Engineering Challenge 2026**: a
baseline-vs-advanced coding-agent harness with trajectory capture, an
adversarial eval set, and a one-command reproduction path.

Everything here is problem-agnostic. It exists so that when the problem
statement lands, you spend your hours on the problem instead of on plumbing.

## Why it is shaped like this

The rubric is 45% things that have nothing to do with your idea:

| Criterion | Weight | Where this repo answers it |
| --- | ---: | --- |
| Agent solution & engineering | 30% | `src/` — one `Agent` interface, two implementations |
| End-to-end quality | 20% | `tests/` — adversarial suite, not happy-path decoration |
| Problem & user value | 15% | `docs/DECISIONS.md` — the ambiguities you named |
| Measured improvement | 15% | `artifacts/results/comparison.md` — regenerated, never retyped |
| Reproducibility | 15% | `make repro`, pinned lockfile, Dockerfile |
| Failure insights | 5% | `docs/FAILURE_INSIGHTS.md` |

Agent engineering and reproducibility are also tie-breaks #1 and #2.

## Quickstart

```bash
make setup     # install pinned deps
make test      # harness tests (no credentials needed)
make repro     # setup -> test -> baseline -> advanced -> comparison report
```

`make repro` writes `artifacts/results/comparison.md`. **Every number in your
write-up and video should be copy-pasted from that file.**

## Layout

```
src/
  config.py        Every knob that can change a result, in one place
  model.py         THE seam -- swap in the real agent call here (one place, both agents)
  agent_base.py    The contract both agents satisfy
  baseline.py      Single-shot, no verification (the honest control)
  advanced.py      plan -> act -> verify -> repair (the improvement)
  trajectory.py    JSONL capture: instructions, steps, tool calls AND tool results,
                   feedback, retries, human checkpoints -> deliverable #4
  approval.py      Rule Book 4/5 human-approval gate; fails closed
  metrics.py       Metric definitions, so "improvement" means one thing everywhere
evals/
  tasks.yaml       REPLACE with tasks from the real problem statement
  runner.py        Runs an agent over the task set
  compare.py       Baseline vs advanced -> comparison.md
prompts/
  baseline.md      Instructions that shape the baseline agent (required deliverable)
  advanced.md      Instructions that shape the advanced agent -- diff against baseline
docs/
  SOLUTION_README_TEMPLATE.md  README shape the brief requires (user/bottleneck/value)
  CHANGELOG.md              Deliverable #1 -- iteration journal + failure mode + hot take
  REPRODUCTION.md           Deliverable #2 -- clean env, 3 command sets, runtime + cost
  VIDEO_SCRIPT.md           Deliverable #3 -- timed to the brief's exact beat order
  DECISIONS.md              Ambiguity log -- fill in as you go, not at the end
  EXPERIMENTS.md            Kept vs removed -- the video requires naming a removal
  FAILURE_INSIGHTS.md       The 5% most people skip
  PRIOR_ART.md              Rule Book 2 -- what existed before vs what you added
  TOOLS_DISCLOSURE.md       Coding agents used, required by the FAQs
  SUBMISSION_CHECKLIST.md   Run this before you submit
artifacts/
  trajectories/    JSONL, one file per agent per task
  results/         Metrics JSON + the comparison report
```

## The three places you edit once the problem lands

1. **`src/model.py::complete()`** — wire in the real agent call. One seam, so
   baseline and advanced provably share a model and the delta is attributable
   to architecture.
2. **`evals/tasks.yaml`** — replace the placeholder tasks with real ones. Keep
   the `happy_path` / `edge_case` / `failure_mode` split; a test suite that only
   covers the happy path proves your agent can write a happy path.
3. **`src/baseline.py` and `src/advanced.py`** — the actual solution logic.

Everything else should survive contact with the problem unchanged.

## Two warnings

**Do not sandbag the baseline.** An artificially weak control inflates your
measured improvement and reads as dishonest to any judge who opens the code.

**Do not retype numbers.** If a figure appears in the video or the changelog and
not in `comparison.md`, it is unverifiable, and unverifiable correctness scores
as zero rather than partial credit.

## Status

The `complete()` function currently returns a deterministic offline stub, so the
whole pipeline runs and is testable before any credentials exist. Replace it.


## Rule Book compliance built in

| Rule | How this repo handles it |
| --- | --- |
| R2 — declare what existed before | `docs/PRIOR_ART.md`; **this scaffolding is pre-existing and must be declared** |
| R4 — consequential actions gated | `src/approval.py` fails closed; simulated unless a named reviewer approves |
| R5 — qualified human reviewer | Live execution refused when no reviewer is identified |
| R8 — no credentials in submission | `trajectory.py` redacts anything key/token/secret-shaped before it reaches disk |
| R9 — claims connect to evidence | Every number regenerates into `artifacts/results/comparison.md` |
| R10 — judges can run it | `make repro`, pinned lockfile, Dockerfile |

Tests in `TestSubmissionRequirements` and `TestRuleBookCompliance` fail loudly if
a refactor silently drops any of this.

## Important

**This scaffolding existed before the problem statement.** Rule Book 2 requires
you to say so. `docs/PRIOR_ART.md` is pre-filled for exactly this — do not
delete it, and do not present this harness as competition work.
