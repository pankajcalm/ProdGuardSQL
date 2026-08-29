# Solution video script (5:00 hard cap)

> **Required deliverable #3.** The brief prescribes the beat order, so follow it
> rather than inventing your own:
>
> 1. Begin with the problem and the simple baseline
> 2. Walk through **one realistic execution from start to finish**
> 3. Show the final comparison
> 4. Briefly explain the changelog
> 5. Highlight **the change that contributed most**
> 6. Name **one experiment you removed**
>
> Beat 2 is the one people get wrong — they cut between fragments instead of
> showing a single run end to end. Judges are checking that the thing actually
> works, and an unbroken execution is the only way to prove it.

## Time budget

| Time | Beat | On screen | What you say |
| --- | --- | --- | --- |
| 0:00–0:30 | **Problem** | The problem statement | Who the intended user is, what their bottleneck is, why solving it is valuable. Same three points as the README. No "hi everyone". |
| 0:30–1:00 | **The simple baseline** | `prompts/baseline.md`, one failing run | What the obvious approach does, and where it breaks. Show the failure; don't narrate it. |
| 1:00–2:30 | **One realistic execution, start to finish** | Live terminal, unbroken | A single complete run of the real solution. Let it run. Talk over it: plan → act → verify → repair. This is the longest beat for a reason. |
| 2:30–3:20 | **The final comparison** | `artifacts/results/comparison.md` | Read the actual numbers. State the cost too — steps, tokens, dollars. |
| 3:20–3:50 | **The changelog** | `docs/CHANGELOG.md` | The iteration chain in three sentences: what you saw, what you changed, what happened. |
| 3:50–4:25 | **The change that contributed most** | The diff | Name it and give the ablation number. "Removing this drops pass rate from X to Y." |
| 4:25–4:50 | **One experiment I removed** | `docs/EXPERIMENTS.md` | What you tried, what the data said, why you cut it. This is the most underrated 25 seconds in the video. |
| 4:50–5:00 | **Close** | Main failure mode | Name the failure mode and your hot take in one line each. |

## Rules for this recording

- **Show, don't tell.** A terminal running the failing case beats a slide saying it fails.
- **Do not read your README aloud.** The judges can read.
- **One number per claim.** "Edge-case pass rate went 67% to 100%."
- **Say the cost out loud.** Volunteering the trade-off buys credibility for every other claim.
- **Record the realistic execution in one unbroken take.** Cuts during beat 2 read as hiding something.
- **Check the audio.** Bad audio makes good work feel careless.

## Pre-record checklist

- [ ] All numbers final and regenerated from `make repro`
- [ ] Terminal font readable at 720p; notifications off; clean desktop
- [ ] No credentials visible on screen at any point (Rule Book 8)
- [ ] Dry run timed — under 5:00
- [ ] Every claim in the video traces to a file in the repo (Rule Book 9)
- [ ] Exported in a format the submission form accepts
