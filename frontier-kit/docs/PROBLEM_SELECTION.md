# Choosing the problem

> "Pick a specific and meaningful problem **you understand**." — the brief.
>
> This is the highest-leverage decision of the weekend. It directly sets the
> 15-point Problem & User Value score, and it silently caps four other criteria:
> a problem you cannot evaluate cannot score on Measured Improvement, and a
> problem whose output is prose cannot score on End to End Quality.

## Five filters. A candidate must pass all five.

### 1. Can you get 10+ evaluation cases by tomorrow morning?

The brief: *"Ten or more cases is a good target when the task allows it. Include
one challenging case and explain what it revealed."* Data must be public,
synthetic, or approved anonymous (Rule 7).

If assembling the eval set takes more than ~4 hours, the problem is too big.
**Most attractive ideas die on this filter.** Apply it first and ruthlessly.

### 2. Is the output verifiable rather than prose?

The 20-point End to End Quality criterion asks: *"Would the intended user
consider this output high quality, or does it read as clearly AI generated?"*

That is an explicit anti-slop clause, and it is the second-largest block of
points on the board. It punishes any project whose deliverable is a generated
essay, summary, or report — those read as AI-generated because they are.

**Prefer outputs that are structured and checkable:** a ranking, a score with
citations back to source lines, a diff, a test result, a filled schema, a
flagged discrepancy list. These are judged on whether they are *correct*, not on
whether they *sound* human. Note that all three appendix examples work this way
— a repo quality ranking, a candidate assessment traced to sources, a
translation checked against a glossary. That is not a coincidence.

### 3. Can you define one primary metric before you build?

*"Choose one primary metric that reflects what success means to the user...
Before running the evaluation, define what a good final result looks like."*

If you cannot write the metric down in one sentence today, you will not be able
to defend the improvement on Monday. Write it before any agent code.

### 4. Do you know the domain well enough to spot a wrong answer?

You are the grader. If you cannot tell a good output from a plausible one, you
cannot build the eval set, and the agent's confident errors will pass straight
through you into the submission.

### 5. Does it stay clear of Rules 4–6?

No consequential real-world actions without a sandbox and human approval.
Nothing that materially affects a person without a qualified reviewer in the
loop. Legal and ethical use case, responsible data handling.

Anything that sends messages, moves money, or makes decisions about real named
people needs the approval gate wired in and demonstrated — budget time for it,
or pick a problem that avoids the issue.

## Shape of a strong candidate

> A **<specific role>** currently does **<task>** by **<manual process>**, which
> costs them **<time / errors / money>**. My agent produces **<structured,
> checkable output>**, evaluated on **<one primary metric>** across **<N ≥ 10
> public or synthetic cases>**, against a baseline of **<the manual process, or
> one direct prompt>**.

If you cannot fill every blank, the problem is not scoped yet.

## Scoring your candidates

| Candidate | 10+ cases by tomorrow? | Output verifiable? | Metric in one sentence? | You can grade it? | Rules 4–6 clear? |
| --- | --- | --- | --- | --- | --- |
| | | | | | |
| | | | | | |

Pick the one with the fewest blanks, not the most interesting one. An
excellently executed narrow project beats an ambitious half-finished one on
every criterion, and the brief says so directly: *"Keep your problem scope tight
so the deliverables are achievable within the timeframe."*
