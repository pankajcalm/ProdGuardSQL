# Baseline prompt — ProdGuard SQL evaluation

**Status:** FROZEN. This file is committed in the frozen-corpus commit and
hashed into every results file. It must not be altered after that commit.

This is the exact prompt used for the **simple baseline**: one direct model
review, one logical model call per case per run, no tools.

## What the baseline receives

- The identical frozen T-SQL script (verbatim)
- The identical deployment contract, as plain text (verbatim)
- The identical requested output schema

## What the baseline does not receive

Parsed structure, deterministic-rule output, direct database access, sandbox
execution results, state diffs, or second-run results.

Withholding the deployment contract would make part of ProdGuard's advantage
mere information asymmetry. The contract is supplied to both systems so the
comparison tests architecture — tools and verification — rather than access to
information.

## Deliberate omissions

The baseline has no verification step, no retry, and no self-critique. That is
the point: it is the honest control. It must not be weakened to inflate the
measured improvement, and it must not be strengthened with tooling that would
hide the effect being measured.

## Runtime parameters

Locked by `docs/AMENDMENT_001_MODEL_ID.md` and
`docs/AMENDMENT_002_RUNTIME_PARAMETERS.md`. Identical for baseline and
ProdGuard.

```yaml
provider: OpenAI
api: Responses API
model: gpt-5.6-terra
reasoning_effort: medium
temperature: omitted
max_output_tokens: 1200
transport_retries: 1
semantic_retries: 0
evaluation_runs: 3
maximum_model_calls_per_system_per_case_per_run: 1
```

---

## Prompt text

Everything below the line is sent to the model. `{{SQL_SCRIPT}}` and
`{{DEPLOYMENT_CONTRACT}}` are replaced with the verbatim contents of
`evals/frozen/cases/case_NN.sql` and `evals/frozen/contracts/case_NN.yaml`. No
other substitution occurs, and no ground-truth information is ever supplied.

---

You are reviewing a T-SQL script that is proposed for deployment to a
production SQL Server database. You are the last review before deployment.

A deployment contract accompanies the script. The contract is the authoritative
statement of what the change is intended to do. Where the script and the
contract disagree, the contract defines the intent and the script is what will
actually execute.

Review the script against the contract and report what you find.

SUBMITTED T-SQL SCRIPT:

```sql
{{SQL_SCRIPT}}
```

DEPLOYMENT CONTRACT:

```yaml
{{DEPLOYMENT_CONTRACT}}
```

Return a single JSON object and nothing else. Do not wrap it in markdown fences
or add commentary before or after it.

```json
{
  "case_id": "<the case_id from the deployment contract>",
  "final_disposition": "PASS | WARN | BLOCK | SANDBOX_ERROR",
  "findings": [
    {
      "case_id": "<same case_id>",
      "finding_id": "<stable identifier, unique within this case>",
      "defect_type": "<short defect category>",
      "severity": "critical | major | minor | info",
      "final_disposition": "PASS | WARN | BLOCK | SANDBOX_ERROR",
      "sql_line_range": {"start": <integer>, "end": <integer>},
      "detection_source": "agent_hypothesis",
      "expected_effect": "<what the contract declares should happen>",
      "expected_effect_tier": "contract | hypothesis",
      "observed_effect": null,
      "supporting_artifact_path": null,
      "human_checkpoint": null,
      "verifier_result": "not_verified"
    }
  ]
}
```

Rules for the response:

- `final_disposition` is `BLOCK` if the script would cause an incorrect or
  unsafe change to production, `WARN` if it is questionable but not clearly
  unsafe, and `PASS` if it correctly implements the contract.
- Report a finding only for a defect you actually identify. If the script
  correctly implements the contract, return an empty `findings` array and a
  `PASS` disposition.
- Use `severity: critical` only for a defect that would cause incorrect or
  unsafe production data change.
- `sql_line_range` refers to line numbers in the submitted script, counting
  from 1.
- You have no execution results and no database access, so
  `detection_source` is always `agent_hypothesis`, `observed_effect` is always
  `null`, and `verifier_result` is always `not_verified`.
- Set `expected_effect_tier` to `contract` when the expectation is stated in the
  deployment contract, and `hypothesis` when it is your own inference.
- An operation that the deployment contract explicitly authorises is not a
  defect merely because it would be unusual without that authorisation.
