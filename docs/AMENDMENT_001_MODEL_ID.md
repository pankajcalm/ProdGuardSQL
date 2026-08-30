# Amendment 001 - runtime model identifier reproducibility

**Recorded:** 2026-08-30 (America/New_York)
**Status:** FINAL - runtime model verified and locked

## Decision

Baseline and ProdGuard use the exact same runtime model identifier:

```yaml
requested_model: gpt-5.6-terra
returned_response_model: gpt-5.6-terra
provider: OpenAI
api: Responses API
sdk: openai-python 3.6.0
```

The official OpenAI model page for
[`gpt-5.6-terra`](https://developers.openai.com/api/docs/models/gpt-5.6-terra),
retrieved on 2026-08-30, documents the Responses API, structured outputs, and
reasoning effort `none`. Its Snapshots section exposes only the same undated
identifier. No dated suffix is available to record, so one is not fabricated.
The verified alias, complete parameter record, SDK version, hashes, request ID,
and Git evidence are locked. Because the provider exposes no dated snapshot,
these records cannot guarantee byte-identical future backend behavior; that
limitation must remain disclosed with any reproduced result.

## Successful verification record

Exactly one no-retry, non-sensitive smoke request was made after a
presence-and-non-empty check of `OPENAI_API_KEY`. The key value was not printed,
logged, persisted, or included in an artifact.

```yaml
retrieval_date: 2026-08-30
http_status: 200
x_request_id: req_79458dbcdbc642f0a3003ed2e0a285e9
requested_model: gpt-5.6-terra
returned_response_model: gpt-5.6-terra
sdk_version: 3.6.0
input_tokens: 42
output_tokens: 15
reasoning_tokens: 0
structured_output_valid: true
prompt_sha256: 81a5e98cd1a2a3930a543fbb29f44503864be5133430459c8fe92e539192a870
schema_sha256: 8e6ecfaa86e29d7c63bb937d3f0f27b8243a39b9ef13fc77181dc937f1693ea8
parameter_sha256: cdc43d04c8755c7935479e6b004026af549f3787707a20d6647d8def7f34bdd9
transport_retries: 0
temperature: omitted
store: false
tools: []
```

The containing Git commit is identified in-repository by the exact subject
`test(eval): draft predeclared ProdGuard corpus for independent review`. Its
hash is reported in the external Phase 0E handoff after Git creates the commit;
a commit cannot contain its own hash without changing that hash.

## Lock and change control

The runtime model lock is effective only together with
`AMENDMENT_002_RUNTIME_PARAMETERS.md`. Baseline and ProdGuard must use identical
model parameters. Any model identifier or parameter change requires a new
numbered amendment and a complete fresh evaluation; results from different
configurations may not be combined.
