# Frozen evaluation parameters

Locked by `docs/AMENDMENT_001_MODEL_ID.md` and
`docs/AMENDMENT_002_RUNTIME_PARAMETERS.md`. Changing any value below requires a
new numbered amendment **and a complete fresh evaluation** — not a partial rerun.

## Model

```yaml
provider: OpenAI
api: Responses API
sdk: openai-python 3.6.0
requested_model: gpt-5.6-terra
returned_response_model: gpt-5.6-terra
```

The same runtime model identifier is used for both the baseline and ProdGuard.

## Runtime parameters

```yaml
reasoning_effort: medium
temperature: omitted
max_output_tokens: 1200
transport_retries: 1
semantic_retries: 0
evaluation_runs: 3
maximum_model_calls_per_system_per_case_per_run: 1
```

`transport_retries: 1` means at most one retransmission of the same logical
model call after a transport-layer failure. It is not a semantic retry, an
alternate model, or an additional logical model call.

## Call budget

```
12 cases x 2 systems x 3 runs = 72 logical model calls
```

## Fairness constraints

Baseline and ProdGuard receive:

- identical frozen T-SQL (byte-identical files under `cases/`)
- identical deployment contract text (byte-identical files under `contracts/`)
- identical requested output schema

The baseline additionally does **not** receive parsed structure,
deterministic-rule output, database access, sandbox execution results, state
diffs, or second-run results. The deployment contract is deliberately given to
both, so the measured improvement reflects tools and verification rather than
information asymmetry.

## Integrity constraint

Cases must not be chosen, altered, or removed based on baseline results after
this frozen commit. If the baseline performs unexpectedly well, that is a
finding to report, not a reason to change the evaluation.

## Primary metric

Critical-defect F1, with precision, recall, safe-case false-positive rate, and
disposition accuracy reported alongside. Mean and spread are reported for
LLM-dependent metrics across the three runs. No confidence score is produced by
either system.
