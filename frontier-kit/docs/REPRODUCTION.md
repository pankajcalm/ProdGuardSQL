# Reproduction guide

> **Required deliverable #2**, written — per the brief — *"for someone starting
> from a clean environment,"* with *"the exact commands for the solution, the
> baseline and the evaluation,"* an explanation of *"which data is required and
> what output to expect,"* and *"relevant versions along with approximate
> runtime and cost."*
>
> Rule Book 10: give judges enough access to run the project and reproduce the
> main result. Unverifiable correctness scores as zero, not partial credit.

## 1. Clean environment setup

```bash
git clone <repo-url>
cd <repo>
make setup          # installs pinned deps from requirements.lock
```

No credentials are required to run the evaluation — `src/model.py` ships a
deterministic offline stub. To run against a real model, copy `.env.example` to
`.env` and fill it in.

**Docker alternative (nothing installed locally):**

```bash
docker build -t frontier-kit .
docker run --rm frontier-kit
```

## 2. Exact commands

The brief asks for all three separately:

| What | Command | Produces |
| --- | --- | --- |
| **Baseline** | `make baseline` | `artifacts/results/baseline.json` |
| **Solution** | `make advanced` | `artifacts/results/advanced.json` |
| **Evaluation** | `make compare` | `artifacts/results/comparison.md` |
| Everything | `make repro` | all of the above, from scratch |

## 3. Data required

| Data | Where it comes from | Provenance |
| --- | --- | --- |
| Task set | `evals/tasks.yaml` (in-repo) | Synthetic, authored for this submission |
| _(add any external data)_ | | Public / synthetic / approved anonymous — see `docs/PRIOR_ART.md` |

No private or personal data is required, and none is included (Rule Book 6–8).

## 4. Expected output

A successful `make repro` ends with:

```
[baseline] pass_rate=__._% runtime=_.__s cost=$_.____
[advanced] pass_rate=__._% runtime=_.__s cost=$_.____
Wrote artifacts/results/comparison.md
```

> **Before submitting, replace the above with the real terminal output of a
> clean run**, so a judge can diff their run against yours line by line.

The headline result is the pass-rate row in `artifacts/results/comparison.md`.

## 5. Versions

| Item | Value |
| --- | --- |
| Python | 3.11 (Dockerfile); tested on _____ |
| Dependencies | pinned in `requirements.lock` |
| Model / agent | _(record exactly — a model version change invalidates the numbers)_ |
| Seed | `SEED=1729` |
| Temperature | `0` |
| `PYTHONHASHSEED` | `0` |

The runner records `environment` and an `instructions_sha` into every results
file, so the report states which agent instructions produced its numbers.

## 6. Runtime and cost

| Stage | Runtime | Cost (USD) |
| --- | ---: | ---: |
| `make test` | ~_s | $0.00 |
| `make baseline` | ~_s | $_.__ |
| `make advanced` | ~_s | $_.__ |
| **Full `make repro`** | **~_s** | **$_.__** |

Set `RATE_IN` / `RATE_OUT` in `.env` to your actual per-1k-token rates so the
reported cost is computed rather than estimated. With the offline stub, cost is
$0.00.

## 7. Determinism

`tests/test_harness.py::TestDeterminism` asserts repeated runs at a fixed seed
produce identical output. **If that test fails, the numbers in the write-up are
not reproducible and must not be quoted.**

If the real model is non-deterministic even at temperature 0, say so here,
report a mean over N runs with N stated, and include the variance. Quoting a
single sample from a stochastic system is a correctness error, and a judge who
re-runs will catch it.

## 8. Known gotchas

- `pytest` temp-dir cleanup can fail on some network/mounted filesystems; the
  `test` target pins `--basetemp=.pytest-tmp` to avoid it.
- _(add every one you hit, with the fix — this section is worth more than it looks)_
