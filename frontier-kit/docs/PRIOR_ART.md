# What existed before the competition, and what I added

> **ProdGuard import notice (2026-08-29):** This is an unfilled generic template
> imported with the frontier kit during the hackathon. Its statements about
> pre-existing scaffold authorship are template assertions, not verified
> ProdGuard provenance. The authoritative record for this repository is
> `../../docs/PROVENANCE.md`, which classifies the kit as challenge-period
> imported scaffolding unless stronger external evidence is supplied.

> **Rule Book 2:** "Make it clear what existed before the competition and what
> you added."
>
> This is a compliance requirement, not a formality. Getting it wrong is an
> originality problem; getting it right costs ten minutes and buys credibility
> for everything else in the submission. Fill it in honestly and completely.

## Pre-existing: this harness scaffolding

Written **before the problem statement was read**, as generic competition
scaffolding. It contains no problem-specific logic.

| Component | Path | What it does |
| --- | --- | --- |
| Agent interface | `src/agent_base.py` | Contract shared by both agents |
| Trajectory logger | `src/trajectory.py` | JSONL capture of steps, tools, feedback, checkpoints |
| Eval runner | `evals/runner.py` | Runs an agent over a task set |
| Comparison report | `evals/compare.py` | Baseline vs advanced metrics |
| Approval gate | `src/approval.py` | Rule Book 4/5 human-in-the-loop control |
| Repro tooling | `Makefile`, `Dockerfile`, `requirements.lock` | One-command reproduction |

**Authorship note:** this scaffolding was produced with AI assistance (see
`docs/TOOLS_DISCLOSURE.md`) before the problem was revealed. Declare it here
rather than letting a judge infer it.

## Pre-existing: third-party dependencies

| Dependency | Version | Licence | Used for |
| --- | --- | --- | --- |
| PyYAML | 6.0.2 | MIT | Task set parsing |
| pytest | 8.3.3 | MIT | Test runner |
| _(add each one you introduce)_ | | | |

Rule Book 3 requires every tool and component to be used per its licence and
service terms. If you pull in a model, a framework, or a dataset, it goes in
this table with its licence.

## Added during the competition

> Fill this in as you build. Everything problem-specific belongs here.

| Component | Path | Why it was needed |
| --- | --- | --- |
| _(the actual solution)_ | `src/…` | |
| Real task set | `evals/tasks.yaml` | Derived from the problem statement |
| Agent instructions | `prompts/*.md` | |

## Data provenance

> Rule Book 6 and 7: legal and ethical use case, and data you are allowed to
> share — public, synthetic, or approved anonymous.

| Data | Source | Licence / basis | Public, synthetic, or anonymised? |
| --- | --- | --- | --- |
| … | … | … | … |

If you generate synthetic data, say how, and commit the generator — synthetic
data whose generator is missing is not reproducible.
