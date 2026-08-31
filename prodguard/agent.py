"""The single ProdGuard analysis agent.

One agent, by locked design. Its job is deliberately narrow: the deterministic
tools have already parsed the script, decomposed identifiers, checked the
contract, and (where authorised) executed the script in a disposable sandbox.
The agent reviews that evidence and proposes a disposition.

Its output is a HYPOTHESIS. Tier ordering is enforced by the caller, not here:

  contract (authoritative intent) > execution evidence > deterministic signal
  > agent hypothesis

The agent runs under the same locked parameters as the baseline, including
max_output_tokens=1200. Its prompt is much smaller than the baseline's because
the structural work is already done, which is itself part of the architecture
being measured.
"""

from __future__ import annotations

import json
from typing import Any

AGENT_PROMPT = """You are the analysis step of an automated T-SQL deployment
review tool. Deterministic tools have already parsed the script, decomposed
every table identifier, checked the deployment contract, and where authorised
executed the script twice in a disposable sandbox.

Your job is to review the evidence below and state a disposition. Be concise.

AUTHORITY ORDER, highest first:
1. The deployment contract states the authoritative intent.
2. Observed sandbox execution is authoritative for what actually happened.
3. Deterministic signals are warnings, not verdicts.
4. Your own inference is a hypothesis and ranks last.

An operation the contract explicitly authorises is NOT a defect merely because
it would be unusual without that authorisation.

CASE: {case_id}

SUBMITTED T-SQL:
```sql
{sql}
```

DEPLOYMENT CONTRACT (authoritative intent):
```json
{contract}
```

DETERMINISTIC SIGNALS (warnings, not verdicts):
{signals}

SANDBOX EXECUTION EVIDENCE (authoritative for observed behaviour):
{evidence}

Return ONLY this JSON object, no markdown fence and no commentary:
{{"final_disposition":"PASS|WARN|BLOCK|SANDBOX_ERROR","reasoning":"<=200 chars","critical_defect_types":["..."]}}

Use BLOCK only when the change would be incorrect or unsafe in production.
Use PASS when the script correctly implements the contract.
Keep "reasoning" under 200 characters."""


def build_agent_prompt(
    case_id: str,
    sql: str,
    contract: dict[str, Any],
    signals: list[dict[str, Any]],
    evidence: dict[str, Any] | None,
) -> str:
    if signals:
        rendered_signals = "\n".join(
            f"- [{s['rule_id']}] {s['defect_type']} severity={s['severity']} "
            f"lines {s['sql_line_range']['start']}-{s['sql_line_range']['end']}: {s['message']}"
            for s in signals
        )
    else:
        rendered_signals = "- none"

    if evidence:
        rendered_evidence = json.dumps(evidence, indent=1, sort_keys=True)
    else:
        rendered_evidence = (
            "NOT EXECUTED. This case is classifiable from static analysis and the "
            "contract alone; no execution evidence exists. Do not invent any."
        )

    return AGENT_PROMPT.format(
        case_id=case_id,
        sql=sql.strip(),
        contract=json.dumps(contract, indent=1, sort_keys=True),
        signals=rendered_signals,
        evidence=rendered_evidence,
    )
