# Amendment 001 - runtime model identifier reproducibility

**Recorded:** 2026-08-29 (America/New_York)
**Status:** PROVISIONAL; runtime model lock blocked by exhausted API credits

## Reason for the amendment

`PRODGUARD_SPEC_V2_FINAL.md` section 9 requests a dated model snapshot rather
than a floating alias. The current official OpenAI model page for
[`gpt-5.6-terra`](https://developers.openai.com/api/docs/models/gpt-5.6-terra),
retrieved on 2026-08-29, exposes the accepted model ID `gpt-5.6-terra` but does
not expose a distinct dated snapshot suffix. Its Snapshots section repeats the
same undated identifier. A dated identifier must not be fabricated.

The one authorized API smoke request asked for `gpt-5.6-terra` but returned HTTP
429 `insufficient_quota` / `credit_balance_exhausted` before a model response was
created. Consequently, `response.model` is unavailable and the candidate is not
locked by this amendment.

## Replacement reproducibility record

If API billing is restored and the candidate is accepted after a successful
smoke request, reproducibility will pin and record all of the following:

- exact requested model ID;
- exact returned `response.model` value;
- official OpenAI Python SDK version;
- reasoning effort, output-token cap, retry policy, temperature omission, and
  every other request parameter;
- the exact prompt hash and structured-output schema hash;
- HTTP request ID and safely available rate-limit metadata;
- provider-reported token usage;
- official model/pricing retrieval date and source URLs;
- Git commit containing the frozen prompts and configuration.

Any future appearance of an official dated snapshot requires a new explicit
amendment and fresh evaluation; it must not be silently substituted.

## Current candidate configuration

The retained candidate, pending successful access verification, is:

```yaml
model: gpt-5.6-terra
reasoning_effort: medium
temperature: omitted
max_output_tokens: 1200
transport_retries: 1
semantic_retries: 0
evaluation_runs: 3
```

This is a candidate configuration, not a verified or locked runtime model.
