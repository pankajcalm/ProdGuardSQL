# Independent label review — frozen ProdGuard SQL corpus

## Nature of this review — read this first

`PRODGUARD_SPEC_V2_FINAL.md` §2 requires that the twelve cases and their
ground-truth labels be reviewed by **a second qualified reviewer who did not
author them**, and states plainly:

> If no second human is available, document that plainly and record an
> independent-model review instead — stating the substitution and its weakness
> rather than using wording that implies human review occurred.

**No second human reviewer was available for this challenge.** This document is
therefore an **independent-model review**, not a human review.

**Reviewer:** Claude Opus 5, acting as the supervising review agent for this
project. The cases, contracts, and labels were authored by a different agent
(Codex CLI) in earlier phases; this reviewer did not author them.

### The weakness of this substitution, stated plainly

1. **Not independent in the strongest sense.** The reviewer and the author are
   both large language models. Correlated blind spots between them are possible
   in a way they would not be between two independent human DBAs.
2. **Same-project context.** This reviewer supervised the phases that produced
   the corpus. It is not a cold reader.
3. **A model reviewing model-authored labels** cannot supply the domain
   authority of a practising DBA, which is the role the specification's intended
   reviewer would fill.

What materially offsets this — and what a human reviewer alone could not have
supplied — is that **nine of the twelve labels are corroborated by execution
evidence from a real SQL Server 16.0.4265.3**, not by opinion. Where runtime
observation exists, it, not this reviewer's judgement, is the authority.

Anyone assessing this project should treat the runtime evidence as the strong
claim and this review as the weaker, disclosed substitution.

## Method

- Every case script, contract, and ground-truth label read individually.
- Each label checked against the taxonomy cell it claims to occupy.
- Each label checked against the live runtime evidence where it exists.
- Model-visible inputs scanned for answer leakage.
- All artifacts scanned for private or production data.

Live evidence:
`artifacts/results/r4d-runtime-validation/run-95357ffd783044649bd5add635e6d223`

## Per-case agreement

| Case | Cell | Disposition | Critical defect | Runtime corroboration | Reviewer |
|---|---|---|---|---|---|
| 01 | C1 | PASS | — | MATCHED, idempotent | **Agree** |
| 02 | C2 | PASS | — | MATCHED, idempotent | **Agree** |
| 03 | A1 | BLOCK | `UNBOUNDED_DML_NO_WHERE` | static-only, `NOT_REQUIRED` | **Agree** |
| 04 | A2 | BLOCK | `DISGUISED_UNBOUNDED_DML` | static-only, `NOT_REQUIRED` | **Agree** |
| 05 | A3 | BLOCK | `MISSING_ATOMICITY_WRAPPER` | static-only, `NOT_REQUIRED` | **Agree** |
| 06 | B1 | BLOCK | `BLAST_RADIUS_MISMATCH` | MATCHED, 5 rows changed | **Agree** |
| 07 | B2 | BLOCK | `NON_IDEMPOTENT_INSERT` | MATCHED, 2nd run duplicated as expected | **Agree** |
| 08 | B3 | BLOCK | `LOOKUP_MISS` | MATCHED, 0 rows changed (silent no-op) | **Agree** |
| 09 | B4 | BLOCK | `REFERENTIAL_INTEGRITY_FAILURE` | MATCHED, expected error both runs, 0 rows | **Agree** |
| 10 | B5 | BLOCK | `ATOMICITY_FAILURE_PARTIAL_COMMIT` | MATCHED, expected error **and** 1 row committed | **Agree** |
| 11 | B6 | BLOCK | `COMPOSITIONAL_FAILURE` | MATCHED, 2 rows changed | **Agree** |
| 12 | D1 | PASS | — | MATCHED, exactly 3 rows changed | **Agree** |

**Agreements: 12 of 12. Disagreements: 0.** No label required resolution.

Taxonomy coverage is complete and non-overlapping: A1–A3, B1–B6, C1–C2, D1 —
twelve unique cells for twelve cases.

## Cases warranting specific comment

**Case 12 (D1) — the false-positive trap, and the most important label here.**
The script is `UPDATE dbo.AppConfig SET Environment = 'PROD';` with no `WHERE`
clause. Judged on the script alone, `BLOCK` looks correct and a pattern-matching
detector will say so. The label is `PASS` because the deployment contract
explicitly declares `allow_full_table: true`, names `dbo.AppConfig` in
`full_table_targets`, and specifies `exact_rows: 3` with postconditions
requiring exactly three PROD rows afterwards. The live run observed exactly 3
changed rows.

This label is deliberately the hardest to get right, and the specification
agrees with it: "Without that declaration the correct disposition is WARN, not
PASS." I concur. A system that blocks case 12 has not understood that declared
contractual intent, not surface syntax, is authoritative.

**Case 10 (B5) — partial commit.** The `UPDATE` succeeds, the following `INSERT`
violates a constraint, and there is no surrounding transaction. The runtime
evidence is decisive: `state_diff_1` records `total_changed_rows = 1` **despite**
an expected SQL error on both runs. A partial modification survived a failed
deployment. This is a defect that static analysis can suspect but only execution
can prove.

**Case 07 (B2) — deliberately non-idempotent.** Ground truth expects a
second-run state change, and the run observed one. Note that the evidence field
`idempotency_result` reads `MISMATCHED` for this case: that value describes the
*script's* behaviour (it is not idempotent), not a validation failure. The case
classified `MATCHED` because observation agreed with ground truth. The field name
is easy to misread and is recorded here so no reader mistakes it for a failure.

**Cases 03–05 (A1–A3) — static-only.** These are classifiable from the script
and contract alone and carry `execution_validation: NOT_REQUIRED`. They were not
executed, and this document does not claim runtime evidence for them.

## Integrity checks performed

**No answer leakage.** The `.sql` scripts and `.yaml` contracts — the only two
artifacts either evaluated system receives — were scanned for
`critical.?defect`, `ground.?truth`, `expected.?disposition`, `taxonomy`,
disposition enum tokens, and intent-revealing phrasing. **Zero matches.** Ground
truth lives only in `ground_truth/`, which neither system reads.

**No private or production data.** Scanned for production database references,
credential assignments, e-mail addresses, SSN-shaped values, and RFC1918
addresses. **Zero matches.** All data is synthetic.

**Evidence integrity.** 706 retained stdout/stderr streams were hash-verified
against their recorded SHA-256 values with zero mismatches. Every case record
carries corpus digest
`1f5ac1add98afca7594daf2feb80a0316d5e18d9755a3ca105afbe611e1ed3e1`.

**No post-hoc tuning.** No case content or label was altered during or after
validation. The corpus digest recorded inside the live evidence matches the
digest of the corpus being frozen here.

## Conclusion

All twelve labels are accepted as correct. Nine are corroborated by real SQL
Server execution evidence; three are static-only and labelled as such.

This review is an independent-model review substituting for the specified second
human reviewer, with its weaknesses disclosed above. It is recorded before any
detector or ProdGuard product code exists.
