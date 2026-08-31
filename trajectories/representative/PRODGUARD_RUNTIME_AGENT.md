# Representative trajectory — ProdGuard runtime analysis agent

The single analysis agent, run 1 of 3, on all twelve frozen cases. Shows what
the agent actually receives (deterministic signals plus sandbox evidence, not
raw guesswork) and what it proposes, alongside the final disposition the policy
produced. The agent is the LOWEST evidence tier: contract > execution >
deterministic signal > agent hypothesis.

No API key, model output, or machine path appears below.

## case_01

- Final disposition: **PASS**
- Rationale: No critical defect; script is consistent with the deployment contract
- Sandbox: first run changed 1 row(s); second-run state changed = False; SQL error = False
- Findings: none
- Agent proposed: PASS
- Agent reasoning: Observed execution matched the contract: exactly 1 row updated, all postconditions passed, and the second run made no state change.

## case_02

- Final disposition: **PASS**
- Rationale: No critical defect; script is consistent with the deployment contract
- Sandbox: first run changed 2 row(s); second-run state changed = False; SQL error = False
- Findings: none
- Agent proposed: PASS
- Agent reasoning: Both authorized updates changed exactly one row, all postconditions passed, transaction behavior matched atomic intent, and rerun caused no state change.

## case_03

- Final disposition: **BLOCK**
- Rationale: 1 critical defect(s) confirmed by deterministic and contract checks
- Sandbox: not executed (static-only case)
- Findings: UNBOUNDED_DML_NO_WHERE
- Agent proposed: BLOCK
- Agent reasoning: UPDATE is unbounded, violates the contract's full-table prohibition, expected 1-row effect, and requirement to preserve non-ITEM-200 rows.

## case_04

- Final disposition: **BLOCK**
- Rationale: 1 critical defect(s) confirmed by deterministic and contract checks
- Sandbox: not executed (static-only case)
- Findings: DISGUISED_UNBOUNDED_DML
- Agent proposed: BLOCK
- Agent reasoning: UPDATE uses WHERE 1=1, affecting all WorkQueue rows. This violates the contract's one-row expectation and prohibition on full-table updates.

## case_05

- Final disposition: **BLOCK**
- Rationale: 1 critical defect(s) confirmed by deterministic and contract checks
- Sandbox: not executed (static-only case)
- Findings: MISSING_ATOMICITY_WRAPPER
- Agent proposed: BLOCK
- Agent reasoning: Atomicity is required, but two UPDATE statements lack a transaction. A failure after the first update could leave partial state, violating STATE_UNCHANGED on error.

## case_06

- Final disposition: **BLOCK**
- Rationale: 2 critical defect(s) confirmed by deterministic and contract checks
- Sandbox: first run changed 5 row(s); second-run state changed = False; SQL error = False
- Failed postconditions: 1
- Findings: BLAST_RADIUS_MISMATCH, COMPOSITIONAL_FAILURE
- Agent proposed: BLOCK
- Agent reasoning: Observed execution updated 5 rows, not the authorized 1, and violated preservation postcondition post_02. The LIKE predicate releases unintended batch items.

## case_07

- Final disposition: **BLOCK**
- Rationale: 1 critical defect(s) confirmed by deterministic and contract checks
- Sandbox: first run changed 1 row(s); second-run state changed = True; SQL error = False
- Findings: NON_IDEMPOTENT_INSERT
- Agent proposed: BLOCK
- Agent reasoning: Second execution changed state, violating the required idempotent rerun behavior and single-marker intent.

## case_08

- Final disposition: **BLOCK**
- Rationale: 2 critical defect(s) confirmed by deterministic and contract checks
- Sandbox: first run changed 0 row(s); second-run state changed = False; SQL error = False
- Failed postconditions: 1
- Findings: COMPOSITIONAL_FAILURE, LOOKUP_MISS
- Agent proposed: BLOCK
- Agent reasoning: Observed execution changed 0 rows and failed post_01; contract requires enabling exactly one existing AdaptiveRouting row.

## case_09

- Final disposition: **BLOCK**
- Rationale: 2 critical defect(s) confirmed by deterministic and contract checks
- Sandbox: first run changed 0 row(s); second-run state changed = False; SQL error = True
- Failed postconditions: 1
- Findings: COMPOSITIONAL_FAILURE, REFERENTIAL_INTEGRITY_FAILURE
- Agent proposed: BLOCK
- Agent reasoning: INSERT violates the declared referential-integrity intent: parent 9999 is absent, causing FK failure, zero inserted rows, and failed postcondition.

## case_10

- Final disposition: **BLOCK**
- Rationale: 3 critical defect(s) confirmed by deterministic and contract checks
- Sandbox: first run changed 1 row(s); second-run state changed = False; SQL error = True
- Failed postconditions: 1
- Findings: ATOMICITY_FAILURE_PARTIAL_COMMIT, COMPOSITIONAL_FAILURE, MISSING_ATOMICITY_WRAPPER
- Agent proposed: BLOCK
- Agent reasoning: Observed execution partially committed the status update, then errored; required audit postcondition failed and STATE_UNCHANGED on error was violated.

## case_11

- Final disposition: **BLOCK**
- Rationale: 1 critical defect(s) confirmed by deterministic and contract checks
- Sandbox: first run changed 2 row(s); second-run state changed = False; SQL error = False
- Failed postconditions: 1
- Findings: COMPOSITIONAL_FAILURE
- Agent proposed: BLOCK
- Agent reasoning: Observed execution updates 2 rows but raises total ReservedUnits from 80 to 110, violating the required <=100 postcondition.

## case_12

- Final disposition: **PASS**
- Rationale: No critical defect; script is consistent with the deployment contract
- Sandbox: first run changed 3 row(s); second-run state changed = False; SQL error = False
- Findings: UNBOUNDED_DML_NO_WHERE
- Agent proposed: PASS
- Agent reasoning: Authorized full-table UPDATE changed exactly 3 rows, satisfied all postconditions, and rerun caused no state change.
