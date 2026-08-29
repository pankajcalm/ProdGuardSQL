# Failure insights

> **Scored at 5%**, and cheap to earn: "turn observed failure modes into
> practical lessons for building more reliable agents." Small weight, but it is
> also the section most entrants will skip entirely.
>
> This is the file where you are rewarded for what went *wrong*.

## Failures the baseline made that the advanced version fixed

| Failure | Task | Root cause | Fix | Verified by |
| --- | --- | --- | --- | --- |
| Silent partial output accepted | `edge_01` | No verification step; any response treated as success | Explicit verify + reject | `tests/…` |
| … | … | … | … | … |

## Failures that remain

Be specific and honest. Anything listed in the "Remaining failures" section of
`artifacts/results/comparison.md` belongs here with an explanation.

| Failure | Why it remains | What would fix it | Why I didn't |
| --- | --- | --- | --- |
| … | … | … | Ran out of time / would trade X for Y |

## Generalisable lessons

Three or four, each one sentence, each earned from something you actually
observed in `artifacts/trajectories/` — not from general knowledge about agents.

1. …
2. …
3. …

## Evidence

Point to the specific trajectory files that show each failure:

- `artifacts/trajectories/baseline__edge_01__*.jsonl` — shows the unverified accept
- …
