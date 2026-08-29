# Improvement Changelog

> **Required deliverable #1.** The brief prescribes this table's structure —
> use it rather than inventing your own. Add one entry for every important
> experiment: what you tried, why you tried it, the result under the *same*
> evaluation method, and what you decided next. **Include experiments you later
> removed and explain what they taught you about the problem.**

| Stage | What you tried and why | Evidence | Decision / learning |
| --- | --- | --- | --- |
| **Baseline** | Started with _(one direct prompt / simple script / the manual process people use today)_ | _(baseline result on the shared eval set)_ | Established the starting point |
| **Iteration 1** | Added _(better context / a tool / memory / verification / a skill / orchestration)_ to address _(the failure you observed)_ | _(new result, same metric, same cases)_ | Kept / revised / removed |
| **Iteration 2** | Added _(…)_ after observing _(…)_ | _(new result)_ | Kept / revised / removed |
| **Iteration 3** | Changed _(…)_ to improve _(…)_ | _(new result)_ | Kept / revised / removed |
| **Removed** | Tried _(…)_ | _(result that did not justify it)_ | **Removed** — taught me _(what it revealed about the problem)_ |
| **Final** | Combined the changes that worked | _(final result)_ | Main contribution: _(name it)_ |

Every "Evidence" cell must point at a real artifact — a row in
`artifacts/results/comparison.md`, a trajectory file, a test output. Rule 9:
connect every claim about results to the evidence you submit.

## Fair-comparison statement

> *"Keep the comparison fair by giving the baseline and final solution the same
> task and evaluation cases. Explain any meaningful difference in the resources
> available to each one."*

- Same eval cases for both: **yes / no** — _(if no, explain)_
- Baseline used: _(model, tools, context available)_
- Final solution used: _(model, tools, context available)_
- Meaningful resource differences: _(state them plainly; an unexplained
  resource gap invalidates the comparison)_

## The challenging case

> *"Include one challenging case and explain what it revealed."*

**Case:** `_____`
**Why it's hard:** _(the property that breaks naive approaches)_
**Baseline result:** _____
**Final result:** _____
**What it revealed:** _(the thing you would not have learned from the other nine)_

## Main failure mode

> Required closing element #1.

**The failure mode:** _(name it precisely — one specific way the system fails,
not a list of caveats)_

**Evidence:** `artifacts/trajectories/…` — the run where it happens.

**What would fix it, and why I didn't:** _____

## Hot take

> Required closing element #2 — and it is a scored criterion in its own right
> (5 pts): *"A strong insight turns an observed failure mode into a practical
> lesson for building more reliable agents. What did you learn and how would it
> change what you build next?"*
>
> Note the shape they want: **observed failure → transferable lesson → what you'd
> do differently.** Not a general opinion about AI. Your trajectories are
> evidence nobody else has; use them.

**What I observed:** _____
**What it taught me:** _____
**What I'd build differently next time:** _____
