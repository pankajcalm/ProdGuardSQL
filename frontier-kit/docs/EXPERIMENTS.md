# Experiment log

> The video brief explicitly asks you to highlight **"the change that
> contributed most, and one experiment you removed."** You cannot name a removed
> experiment convincingly at the end of the weekend unless you logged it when it
> happened. Two minutes per entry, written as you go.
>
> This file also feeds the Improvement Changelog, which requires each entry be
> "connected to the evidence that guided your next decision."

## Kept

| # | Experiment | Hypothesis | Result | Evidence | Verdict |
| --- | --- | --- | --- | --- | --- |
| E1 | Add verify step after generation | Silent failures are the dominant error mode | Pass rate 75% → 100% on stub set | `comparison.md` §Headline | **Kept** — largest single contributor |
| E2 | … | … | … | … | Kept |

## Removed

> At least one of these gets named in the video. A removed experiment is
> evidence you measured rather than guessed — it reads as rigour, not failure.

| # | Experiment | Hypothesis | What actually happened | Why removed | Evidence |
| --- | --- | --- | --- | --- | --- |
| E3 | _(e.g. unbounded repair loop)_ | More repairs → higher pass rate | Gains flattened after 2 attempts while cost kept climbing | Cost with no accuracy return | `artifacts/results/…` |
| E4 | … | … | … | … | … |

## The change that contributed most

Name it, and give the number:

> **E_ : _______ ** — moved ______ from ______ to ______.

Verify this claim by actually removing the change and re-running, rather than
asserting it. An ablation takes ten minutes and turns an opinion into evidence.
