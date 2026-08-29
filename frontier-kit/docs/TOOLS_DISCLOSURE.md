# Coding agent and tool disclosure

> **Required.** The FAQs state coding-agent use is required and that you must
> disclose the tools you use and submit the required trajectories or traces.
> Deliverable #4 asks for representative trajectories for **every agent you
> used** — that includes the agents you used to *build* the solution, not only
> the agents *inside* it.
>
> This distinction catches people out. Log your build sessions from the start;
> you cannot reconstruct them afterwards.

## Agents used to build the submission

| Tool | Version / model | What I used it for | Trajectory evidence |
| --- | --- | --- | --- |
| … | … | Scaffolding, refactors, test generation | `artifacts/trajectories/build/…` |

## Agents inside the submitted solution

| Agent | Instructions | Model | Trajectory evidence |
| --- | --- | --- | --- |
| baseline | `prompts/baseline.md` | see `src/config.py` | `artifacts/trajectories/baseline__*.jsonl` |
| advanced | `prompts/advanced.md` | see `src/config.py` | `artifacts/trajectories/advanced__*.jsonl` |

## How to capture build-time trajectories

Whatever coding agent you use, export the session transcripts and drop them in
`artifacts/trajectories/build/`. If your tool has no export, keep a running log:
the prompt you gave, what it produced, what you rejected and why. The "what I
rejected and why" column is the one that demonstrates judgment.

## Terms compliance

Rule Book 3: every tool used according to its licence and service terms.

- [ ] Each tool above is used within its terms of service
- [ ] No tool output is included that its licence forbids redistributing
- [ ] micro1's ownership terms are understood (submissions are owned by micro1
      and may be used for AI model training and evaluation, per the Hackathon
      Participation Agreement accepted at registration)
