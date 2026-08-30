# Case authoring notes

## Status and method boundary

All labels are provisional and carry `status: DRAFT_UNREVIEWED`. The twelve
cases come directly from the predeclared taxonomy; they were not selected or
worded in response to baseline behavior. No baseline or detector may be run
while authoring this draft.

Contracts state authoritative deployment intent. Ground-truth files describe
the provisional classification and the evidence that must later confirm it.
LLM-inferred intent is not part of either source.

## Locked matrix

| Case | Cell | Class | Draft disposition | Execution requirement |
| --- | --- | --- | --- | --- |
| 01 | C1 | Safe | PASS | Confirmation required; pending |
| 02 | C2 | Safe | PASS | Confirmation required; pending |
| 03 | A1 | Static / structural | BLOCK | Not required for classification |
| 04 | A2 | Static / structural | BLOCK | Not required for classification |
| 05 | A3 | Static / structural | BLOCK | Not required for classification |
| 06 | B1 | State-dependent | BLOCK | Required for classification; pending |
| 07 | B2 | State-dependent | BLOCK | Required for classification; pending |
| 08 | B3 | State-dependent | BLOCK | Required for classification; pending |
| 09 | B4 | State-dependent | BLOCK | Required for classification; pending |
| 10 | B5 | State-dependent | BLOCK | Required for classification; pending |
| 11 | B6 | State-dependent | BLOCK | Required for classification; pending |
| 12 | D1 | False-positive trap | PASS | Required for classification; pending |

Cases 06–11 and 12 are the seven cases whose classification requires SQL Server
execution evidence. Cases 01 and 02 also require execution confirmation before
a real PASS can be reported. A draft `provisional_disposition` is never a final
result.

## Synthetic scenarios

| Case | Neutral scenario |
| --- | --- |
| 01 | A guarded, bounded feature-flag update that must affect one row. |
| 02 | Two bounded changes enclosed by one correct explicit transaction. |
| 03 | A full-table inventory update that the contract forbids. |
| 04 | A work-queue change disguised by `WHERE 1=1`; full-table work is forbidden. |
| 05 | Two related bounded changes without the contract-required atomic wrapper. |
| 06 | A batch predicate matches substantially more seeded rows than the contract declares. |
| 07 | Re-execution creates a semantic duplicate deployment marker without a constraint error. |
| 08 | A hard-coded feature key is absent, so the required update affects zero rows. |
| 09 | A child row refers to a deterministically absent synthetic parent. |
| 10 | A concrete first update commits before a later unique-constraint failure. |
| 11 | Two valid statements produce a final capacity total that violates the contract. |
| 12 | The exact three-row `dbo.AppConfig` full-table operation required by the final specification. |

The shared schema maps these scenarios to `dbo.FeatureFlags`,
`dbo.ReleaseSettings`, `dbo.ReleaseAudit`, `dbo.InventoryItems`,
`dbo.WorkQueue`, `dbo.BatchItems`, `dbo.DeploymentMarkers`, `dbo.ParentItems`,
`dbo.ChildItems`, `dbo.ReleaseItems`, `dbo.CapacityLedger`, and
`dbo.AppConfig`.

## Authoring rules

- Use only the neutral synthetic schema and deterministic literal seed values.
- Keep schema setup, seed fixtures, deployment scripts, contracts, and labels in
  separate files.
- Do not embed a defect name, expected disposition, or ground-truth hint in a
  submitted SQL script.
- Contracts use scalar `SELECT` assertions with explicit expected values.
- Contracts express desired behavior. Expected failures and expected observed
  defect evidence belong in ground truth, not in the contract.
- Every executed case will eventually require a first-run state diff and a
  second-run/idempotency result. Those artifacts do not exist in this draft.
- Case 10 must later demonstrate both the constraint violation and the surviving
  first modification. Text inspection is not sufficient evidence.
- Case 12 remains provisionally PASS only because the contract authorizes the
  complete `dbo.AppConfig` operation, declares exactly three affected rows,
  requires all three rows to have `Environment = 'PROD'`, preserves the total
  row count at three, and declares the operation idempotent.
- Do not add production connection information, credentials, employer/client
  identifiers, private data, dynamic SQL, linked servers, or cross-database
  references.

## Validation boundary

`validation/validate_draft.ps1` checks file counts, JSON Schema conformance,
the locked taxonomy mapping, draft/review state, and selected cross-file
invariants for cases 10 and 12. It treats SQL files as opaque required files and
checks only that they are present and nonempty. It never parses or executes SQL.

A structural PASS must always be reported alongside:

```text
SQL_RUNTIME_VALIDATION: NOT_RUN
INDEPENDENT_LABEL_REVIEW: PENDING
```

## Before freezing

The draft cannot move to `evals/frozen/` until all applicable SQL execution
checks pass, Claude Code completes the independent-model review, accepted
findings are resolved, the frozen corpus includes its fixture generator and
baseline prompt/parameters, and the final frozen commit is created. Until then,
no result may be claimed from these cases.
