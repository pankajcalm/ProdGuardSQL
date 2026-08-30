# Amendment 002 - locked runtime parameters

**Recorded:** 2026-08-30 (America/New_York)
**Status:** FINAL

## Supersession

This amendment supersedes the `temperature: 0` row and the unresolved runtime
parameter TODOs in `PRODGUARD_SPEC_V2_FINAL.md` section 9. The verified model
does not use an explicit temperature in this configuration; temperature is
omitted.

## Locked configuration

The simple baseline and ProdGuard must use this identical configuration:

```yaml
model: gpt-5.6-terra
reasoning_effort: medium
temperature: omitted
max_output_tokens: 1200
transport_retries: 1
semantic_retries: 0
evaluation_runs: 3
maximum_model_calls_per_system_per_case_per_run: 1
```

One transport retry means at most one retransmission of the same logical model
call after a transport failure. It does not authorize a repair prompt, semantic
retry, alternate model, or additional logical model call.

## Evaluation and cost basis

The locked planning basis is:

```text
12 cases x 2 systems x 3 runs = 72 logical model calls
```

Using the official standard short-context rates retrieved on 2026-08-30 and
the existing conservative assumptions of 4,000 uncached input tokens plus the
full 1,200 output-token cap per call, the planning estimate remains $1.6128 per
72-call execution. Three complete executions plus one additional 72-call
development equivalent remain budgeted at $6.4512. Provider-reported call
counts, token usage, and actual cost override this estimate.

## Change control

Changing any field in the locked configuration requires a new numbered
amendment and a complete fresh evaluation of both baseline and ProdGuard on the
same frozen corpus. Results from different parameter sets may not be merged or
presented as one comparison.
