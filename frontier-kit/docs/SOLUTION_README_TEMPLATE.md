# README template for the submitted solution

> The brief is explicit about what the README must do: *"introduce the intended
> user, explain their current bottleneck, and describe why solving it is
> valuable."* That maps directly onto the 15% "Problem & user value" criterion —
> "Solves a meaningful problem for a clearly defined user. Who experiences the
> bottleneck, and why does solving it matter?"
>
> Most entrants will open with architecture. Open with the person instead.
> Copy this into the repo root as `README.md` when the solution exists.

---

# <Project name>

## Who this is for

<A specific person in a specific role. "Backend engineers" is a category, not a
user. "The on-call engineer who inherits a failing nightly ETL job at 3am" is a
user. Name their context.>

## Their bottleneck today

<What they currently do, step by step, and where it costs them. Be concrete
about the cost: time, errors, risk, money. If you can quantify it, quantify it.>

## Why solving it is valuable

<What becomes possible that wasn't. Tie it to the cost above. Avoid "increases
productivity" — say what specifically gets faster, safer, or cheaper, and for
whom.>

## What this does

<Two or three sentences. Then a single runnable example showing the smallest
useful thing.>

## Quickstart

```bash
make setup
make repro
```

See `docs/REPRODUCTION.md` for the clean-environment walkthrough, exact
commands, required data, expected output, versions, runtime and cost.

## How it works

<Architecture, briefly. A diagram if it earns its place. The two agents, the
verification loop, where the human approval gate sits.>

## Agent instructions

- Baseline: `prompts/baseline.md`
- Advanced: `prompts/advanced.md`

## Results

<Paste the headline table from `artifacts/results/comparison.md`. Never retype a
number — copy it, so it cannot drift.>

## Scope: what this deliberately does not do

<Stating what you left out, and why, is judgment. See `docs/DECISIONS.md`.>

## Documentation

| Doc | What's in it |
| --- | --- |
| `docs/CHANGELOG.md` | Improvement Changelog, main failure mode, hot take |
| `docs/REPRODUCTION.md` | Clean-environment reproduction |
| `docs/DECISIONS.md` | Ambiguities found and how I resolved them |
| `docs/EXPERIMENTS.md` | What I tried, what I kept, what I cut |
| `docs/FAILURE_INSIGHTS.md` | Observed failure modes and lessons |
| `docs/PRIOR_ART.md` | What existed before vs what I added (Rule Book 2) |
| `docs/TOOLS_DISCLOSURE.md` | Coding agents used, per the FAQs |
