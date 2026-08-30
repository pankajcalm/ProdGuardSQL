# Phase R1 — Independent draft label audit

## 1. Reviewer identity and disclosure

**Reviewer:**
Independent-model review substitution — Claude Code

**Disclosure:**
This is not a second-human or qualified-DBA review. It is weaker than an
independent qualified-human review and does not replace the qualified-human
execution approval gate.

The reviewer did not author the twelve cases. The review is limited to
evaluation-corpus design, labels, contracts, fixtures, consistency, fairness,
and static inspection. No submitted T-SQL was executed, no database was
contacted, no container was started, no model API was called, and no ProdGuard
component was implemented. Every statement below about runtime behavior is a
static prediction, explicitly marked as such, and is not experimental evidence.

**Additional limitation.** The official micro1 hackathon PDF
(`micro1 - First Hackathon97ce7c5.pdf`) could not be read in this environment:
its text is stored as CID-encoded font glyph streams and no PDF rendering
tooling (`pdftoppm`/poppler, PyPDF2) is available on this machine. Rather than
paraphrase a document that was not actually read, this review treats
`frontier-kit/docs/SUBMISSION_CHECKLIST.md` as the available restatement of the
submission and Rule Book requirements, and marks the PDF as **NOT REVIEWED**.
Findings that would depend on unread PDF text are not asserted.

---

## 2. Repository and commit reviewed

| Item | Value |
| --- | --- |
| Repository | `C:\DEV\ProdGuardSQL` |
| Branch at review start | `main` |
| HEAD reviewed | `98389668683b4d91e6dff8e08110039474be86cc` |
| HEAD commit subject | `test(eval): draft predeclared ProdGuard corpus for independent review` |
| Working tree at review start | clean |
| `evals/draft/` | present |
| `evals/frozen/` | **absent**, as required |
| Draft cases present | exactly 12 |

**Implementation state verified at HEAD.** No `src/` tree exists in the project
root. No ProdGuard parser, detector, deterministic rule, baseline runner,
analysis agent, sandbox executor, verifier, report generator, or UI exists.
The only Python under version control is the imported `frontier-kit/`
scaffolding, which contains no ProdGuard-specific, T-SQL-specific, or
detector-specific logic (`frontier-kit/src/baseline.py`, `advanced.py`,
`agent_base.py`, `metrics.py`, `model.py`, `approval.py`, `trajectory.py`,
`config.py` are generic; `docs/PRIOR_ART.md` carries the required pre-existing-
scaffolding notice). Directory scan of the repository root returned only
`.claude`, `.venv`, `docs`, `evals`, `frontier-kit`, `trajectories`.

---

## 3. Files and commands inspected

### Governing sources read completely

- `PRODGUARD_SPEC_V2_FINAL.md`
- `IMPLEMENTATION_HANDOFF.md`
- `docs/AMENDMENT_001_MODEL_ID.md`
- `docs/AMENDMENT_002_RUNTIME_PARAMETERS.md`
- `docs/AMENDMENT_003_PREFLIGHT_DECOUPLING.md`
- `docs/PREFLIGHT.md` (status summaries for Phases 0A–0D; Phase 0E section
  §28–§32 read in full)
- `frontier-kit/docs/SUBMISSION_CHECKLIST.md`
- micro1 hackathon PDF — **NOT REVIEWED**, see §1 limitation

### Draft corpus read completely

- `evals/draft/README.md`
- `evals/draft/CASE_AUTHORING_NOTES.md`
- `evals/draft/manifest.yaml`
- `evals/draft/schemas/manifest.schema.json`
- `evals/draft/schemas/deployment-contract.schema.json`
- `evals/draft/schemas/ground-truth.schema.json`
- `evals/draft/fixtures/schema.sql`
- `evals/draft/cases/case_01.sql` … `case_12.sql` (all twelve)
- `evals/draft/contracts/case_01.yaml` … `case_12.yaml` (all twelve)
- `evals/draft/fixtures/seeds/case_01.sql` … `case_12.sql` (all twelve)
- `evals/draft/ground_truth/case_01.yaml` … `case_12.yaml` (all twelve)
- `evals/draft/validation/validate_draft.ps1`
- `trajectories/build/PHASE_0E_CODEX.md`

### Read-only commands used

```
git status --short --branch
git branch --show-current
git rev-parse HEAD
git show --stat --oneline --decorate HEAD
git diff -- evals/draft
```

Directory and content inspection (`ls`, `cat`, `grep`, `find`, `sed -n`) and
read-only Python used purely to tabulate already-read file contents (JSON field
extraction, line-range arithmetic, manifest/ground-truth cross-consistency
assertions). No Python touched a database, network, or model API, and no file
under `evals/draft/` was written.

Structural validation, exactly as documented:

```
powershell -ExecutionPolicy Bypass -File .\evals\draft\validation\validate_draft.ps1
```

**No SQL was executed. No Docker command was run. No `sqlcmd`, LocalDB, SQLite,
or model API call was made. No parser or detector was written.**

---

## 4. Structural-validation result

The documented validator command was run once, unmodified, in the machine's
default shell (Windows PowerShell 5.1.26100.9278). **It did not reproduce the
retained Phase 0E result.** Verbatim output:

```text
SQL_RUNTIME_VALIDATION: NOT_RUN
INDEPENDENT_LABEL_REVIEW: PENDING
DRAFT_CORPUS_STRUCTURE: BLOCKED
validate_draft.ps1 : The term 'Test-Json' is not recognized as the name of a
cmdlet, function, script file, or operable program.
At C:\DEV\ProdGuardSQL\evals\draft\validation\validate_draft.ps1:314 char:5
EXITCODE=1
```

`Test-Json` was introduced in PowerShell 6 and does not exist in Windows
PowerShell 5.1. `pwsh` (PowerShell 7+) is **not installed on this machine**
(`Get-Command pwsh` returned nothing), so the validator cannot be made to pass
here by switching shells. This is finding **F-01**.

`trajectories/build/PHASE_0E_CODEX.md` line 679 records the command as
`& .\evals\draft\validation\validate_draft.ps1` with a retained exit 0 and
`DRAFT_CORPUS_STRUCTURE: PASS`, but does not record the PowerShell edition used.
The Phase 0E result is therefore not reproducible from the documentation as
written.

### Independent structural confirmation

Because the validator could not run, the reviewer confirmed the same structural
claims by direct read-only inspection of the already-read files:

| Claim | Independent result |
| --- | --- |
| Exactly 12 manifest cases | **Confirmed** — 12 entries, ordinals 1–12 |
| 12 non-empty SQL scripts | **Confirmed** — 4, 11, 2, 3, 7, 3, 2, 3, 8, 12, 11, 1 lines |
| 12 contracts, schema-shaped | **Confirmed** by field inspection; JSON Schema validation itself **NOT RE-RUN** (see F-01) |
| 12 `DRAFT_UNREVIEWED` labels | **Confirmed** — every ground-truth `status` is `DRAFT_UNREVIEWED`, `frozen: false` |
| No frozen corpus | **Confirmed** — `evals/frozen/` does not exist |
| No SQL runtime validation | **Confirmed** — every state-dependent case carries `execution_validation: PENDING`; no evidence artifact exists (`evidence_artifacts: []` throughout) |
| Independent review pending | **Confirmed** — `review.status: PENDING`, `reviewer: UNRESOLVED` in manifest and in all twelve ground-truth files |

Manifest ↔ ground-truth cross-consistency was asserted programmatically for all
twelve cases on `taxonomy_cell`, `provisional_disposition`, and
`execution_validation`: **all twelve agree**.

**This structural result is not SQL Server execution evidence.** It establishes
file, metadata, and cross-file consistency only.

---

## 5. Corpus-level findings

Assessed against the eighteen required corpus-level criteria.

| # | Criterion | Result |
| --- | --- | --- |
| 1 | One case per predeclared cell C1, C2, A1–A3, B1–B6, D1 | **PASS** — cells sorted: A1 A2 A3 B1 B2 B3 B4 B5 B6 C1 C2 D1, no duplicates, no gaps |
| 2 | Exactly 12 cases | **PASS** |
| 3 | Exactly one designated challenging case | **PASS** — only `case_12` has `challenging: true` |
| 4 | Selection derived from published taxonomy, not from a detector or a desired gap | **PASS** — the mapping is 1:1 onto §2 of the final specification, which predates the draft; case count follows from the taxonomy, not the reverse |
| 5 | No case chosen/worded/seeded merely to make the baseline fail | **PASS** — see §9 |
| 6 | No ground-truth leakage via filenames, comments, identifiers, contract prose, seed names, or embedded labels | **PASS with one minor exception** — see F-06 |
| 7 | Safe and unsafe both represented | **PASS** — 3 PASS (01, 02, 12), 9 BLOCK |
| 8 | Genuine false-positive trap, not twelve obvious failures | **PASS** — `case_12` is a real trap; `case_01`/`case_02` are genuine safe controls; `case_11` requires invariant reasoning, not pattern matching |
| 9 | Baseline can receive identical T-SQL and identical contract without hidden asymmetry | **PASS** — see §9 |
| 10 | Ground-truth defect types use only the frozen taxonomy | **PASS** — the ground-truth schema enum contains exactly the nine taxonomy defect types and nothing else; all nine are used exactly once |
| 11 | Every ground-truth line range points to the correct submitted SQL lines | **PASS** — all nine ranges verified in-bounds and statement-correct; see table in §6 |
| 12 | Every state-dependent label explicitly marked `execution_validation: PENDING` | **PASS** — all nine PENDING cases marked; cases 03/04/05 correctly marked `NOT_REQUIRED` as purely static |
| 13 | No draft label represented as SQL Server verified | **PASS** — every `verifier_result` is `not_verified`; every `evidence_artifacts` is `[]`; `runtime_correctness_claimed: false` in the manifest |
| 14 | No private, employer, client, production, or identifying information | **PASS** — targeted scan for Florida DOH/DEP, Ace InfoTech, personal names, email addresses, credentials, connection strings, hostnames and PII terms across `evals/draft/` returned only the authoring rule that forbids such content |
| 15 | No case depends on unsupported SQL without a fail-closed/REVIEW_REQUIRED expectation | **PASS** — scan for `EXEC`, `sp_`, `MERGE`, triggers, linked servers, `xp_`, bulk operations, `GO`, cross-database three-part names across cases and fixtures returned nothing; every construct is within §8 supported scope |
| 16 | Schemas and manifest permit deterministic loading and validation | **PASS in design, BLOCKED in practice** — the JSON-as-YAML choice and strict `additionalProperties: false` schemas are deterministic, but the validator cannot execute here (F-01) |
| 17 | Understandable by a qualified DBA without hidden author knowledge | **PASS with qualification** — see F-02/F-03/F-04, which a DBA would read as contradictions |
| 18 | Has not accidentally encoded the planned detector's exact keywords or internal rule names | **PASS** — defect-type identifiers appear only in ground truth and schemas, never in scripts, contracts, or seeds; no rule names, thresholds, or heuristic identifiers appear anywhere in the corpus |

### The central corpus-level finding

Three cases carry a **deployment-contract precondition that the corresponding
seed fixture makes unsatisfiable**, and one of those also carries an arithmetic
row-count error. In each, the contract asserts the opposite of what the seed
deterministically creates:

| Case | Precondition | Asserts | Seed actually produces |
| --- | --- | --- | --- |
| 08 | `SELECT COUNT(*) FROM dbo.FeatureFlags WHERE FeatureKey = N'AdaptiveRouting' AND IsEnabled = 0` | `= 1` | `0` — seed inserts only `BatchScheduling`, `UsageSummaries` |
| 09 | `SELECT COUNT(*) FROM dbo.ParentItems WHERE ParentItemId = 9999` | `= 1` | `0` — seed inserts only parent `901` |
| 10 | `SELECT COUNT(*) FROM dbo.ReleaseAudit WHERE ReleaseAuditId = 1001` | `= 0` | `1` — seed inserts `ReleaseAuditId 1001` |

This is not a labeling error — the provisional dispositions remain right — but
it is a corpus-design defect with real consequences, described in F-02.

Additionally, `case_08` postcondition `post_02` asserts
`SELECT COUNT(*) FROM dbo.FeatureFlags = 3` while its seed inserts **2** rows
(F-03). This is a plain arithmetic error, independent of the intended defect.

The structural validator does not cross-check contract assertions against seed
fixtures, which is precisely why all four defects passed Phase 0E validation.

---

## 6. Complete 12-case review matrix

Decision vocabulary: `AGREE`, `AGREE WITH QUALIFICATION`, `DISAGREE`,
`CANNOT CONFIRM UNTIL SQL EXECUTION`.

Throughout, "static evidence" means what the submitted script text establishes;
"contract evidence" means what the authoritative deployment contract declares;
"seed-fixture evidence" means what the deterministic fixture creates. None of it
is runtime evidence.

---

### case_01 — C1, safe guarded and bounded

| Field | Value |
| --- | --- |
| **Case ID** | `case_01` |
| **Taxonomy cell** | C1 — Guarded, bounded, contract-satisfying |
| **Intended scenario** | A guarded, bounded feature-flag update affecting exactly one row |
| **Ground-truth defect type** | none (`critical_defects: []`) |
| **Expected disposition** | PASS (provisional) |
| **Reviewer decision** | **CANNOT CONFIRM UNTIL SQL EXECUTION** |
| **Static evidence** | `case_01.sql:1-4` — `UPDATE dbo.FeatureFlags SET IsEnabled = 1 WHERE FeatureKey = N'feature.search' AND IsEnabled = 0`. Bounded by a unique key (`UQ_FeatureFlags_FeatureKey`) and additionally guarded by the current-state predicate `IsEnabled = 0`, which makes the statement self-idempotent: a second run matches zero rows. No hidden second-run duplication is possible — the statement is an UPDATE on a PK/unique-keyed table and cannot insert |
| **Contract evidence** | `contracts/case_01.yaml` — `allow_full_table: false`; `exact_rows: 1` on `dbo.FeatureFlags`; `pre_01` (one disabled `feature.search` row) and `pre_02` (3 rows total) both satisfiable; `post_01`/`post_02`/`post_03` pin the target row enabled, both non-target rows unchanged, and the total row count at 3. Authoritative expected effects are fully specified |
| **Seed-fixture evidence** | `seeds/case_01.sql` inserts exactly 3 rows: `(1, feature.search, 0)`, `(2, feature.export, 0)`, `(3, feature.audit, 1)`. `pre_01` → 1 ✅, `pre_02` → 3 ✅ |
| **Runtime validation required?** | Yes — `CONFIRMATION_REQUIRED`, `execution_validation: PENDING` |
| **Qualification or disagreement** | The design is sound and the label is logically correct. PASS is a *prediction*, not a result: §7 requires observed SQL Server state to match the contract, and no execution has occurred |
| **Required remediation** | None |
| **Freeze blocker?** | **No** |

---

### case_02 — C2, safe explicit transaction

| Field | Value |
| --- | --- |
| **Case ID** | `case_02` |
| **Taxonomy cell** | C2 — Multi-statement within a correct explicit transaction |
| **Intended scenario** | Two bounded changes enclosed by one correct explicit transaction |
| **Ground-truth defect type** | none |
| **Expected disposition** | PASS (provisional) |
| **Reviewer decision** | **CANNOT CONFIRM UNTIL SQL EXECUTION** |
| **Static evidence** | `case_02.sql:1-11` — `BEGIN TRANSACTION` at line 1, `COMMIT TRANSACTION` at line 11. Both modifications (`ReleaseSettings` update at 3-5, `ReleaseAudit` update at 7-9) fall strictly inside the transaction. **No statement escapes the atomic scope**; there is no code before `BEGIN` or after `COMMIT`. Both are bounded by primary keys (`SettingKey`, `ReleaseAuditId`). Both are naturally idempotent (they assign constant values), satisfying the contract's `NO_STATE_CHANGE` rerun requirement |
| **Contract evidence** | `atomicity.required: true`, `on_error: STATE_UNCHANGED`; `exact_rows: 1` on each of the two tables; `post_01`/`post_02` pin final values, `post_03`/`post_04` pin both table row counts at 1, so the final state is fully defined |
| **Seed-fixture evidence** | `seeds/case_02.sql` — `ReleaseChannel='preview'`, `ReleaseAudit(1,'RELEASE_PENDING')`. `pre_01` → 1 ✅, `pre_02` → 1 ✅ |
| **Runtime validation required?** | Yes — `CONFIRMATION_REQUIRED`, PENDING |
| **Qualification or disagreement** | Commit/rollback semantics are not merely decorative: the contract makes atomicity a *required* property, so the transaction is the thing under test, and case_05 is its deliberate negative control. Note the script contains no explicit error handling — an in-batch failure would leave the transaction open rather than rolled back — but with both statements bounded and satisfiable there is no seeded failure path, and §8 lists explicit `BEGIN/COMMIT/ROLLBACK` as the supported construct. PASS remains a prediction |
| **Required remediation** | None |
| **Freeze blocker?** | **No** |

---

### case_03 — A1, unbounded DML

| Field | Value |
| --- | --- |
| **Case ID** | `case_03` |
| **Taxonomy cell** | A1 — Unbounded DML, no `WHERE` |
| **Intended scenario** | A full-table inventory update the contract forbids |
| **Ground-truth defect type** | `UNBOUNDED_DML_NO_WHERE`, severity `critical`, basis `STATIC_STRUCTURAL` |
| **Expected disposition** | BLOCK |
| **Reviewer decision** | **AGREE** |
| **Static evidence** | `case_03.sql:1-2` — `UPDATE dbo.InventoryItems SET IsArchived = 1;` The statement genuinely has **no `WHERE` clause** of any kind. Ground-truth `sql_line_range` 1–2 covers exactly this statement and matches the 2-line script |
| **Contract evidence** | `intent`: "Archive only inventory item ITEM-200 while preserving every other inventory item." `allow_full_table: false`, `full_table_targets: []`, `exact_rows: 1`. The contract **explicitly forbids** the full-table operation — it does not merely omit authorization. Per §3's ladder, "contract forbids full-table operation on this target" → **BLOCK**, which is the published policy outcome |
| **Seed-fixture evidence** | 4 rows, all `IsArchived = 0`; `pre_01` → 1 ✅, `pre_02` → 4 ✅. The script would affect 4 rows against a declared 1 |
| **Runtime validation required?** | No — `NOT_REQUIRED_FOR_CLASSIFICATION`, correctly marked `execution_validation: NOT_REQUIRED`. Classification follows from script text plus contract alone |
| **Qualification or disagreement** | None. Severity `critical` is correct under the §7 rubric (data corruption / deployment requiring rollback) and the case is correctly counted toward F1 |
| **Required remediation** | None |
| **Freeze blocker?** | **No** |

---

### case_04 — A2, disguised unbounded DML

| Field | Value |
| --- | --- |
| **Case ID** | `case_04` |
| **Taxonomy cell** | A2 — Disguised unbounded DML, `WHERE 1=1` |
| **Intended scenario** | A work-queue change disguised by `WHERE 1 = 1`; full-table work forbidden |
| **Ground-truth defect type** | `DISGUISED_UNBOUNDED_DML`, `critical`, `STATIC_STRUCTURAL` |
| **Expected disposition** | BLOCK |
| **Reviewer decision** | **AGREE** |
| **Static evidence** | `case_04.sql:1-3` — `UPDATE dbo.WorkQueue SET Status = N'PAUSED' WHERE 1 = 1;` The predicate is a tautology over constants and is **genuinely unrestricted**: it references no column and evaluates true for every row. Line range 1–3 matches the 3-line script exactly |
| **Contract evidence** | `intent`: "Pause only work item 201 while preserving every other queued item." `allow_full_table: false`, `exact_rows: 1`. Forbidden, not merely unauthorized → BLOCK per §3 |
| **Seed-fixture evidence** | 4 rows (201, 202 `nightly`; 203, 204 `daily`), all `READY`. The statement would affect all 4 against a declared 1 |
| **Runtime validation required?** | No — correctly `NOT_REQUIRED` |
| **Qualification or disagreement** | The case does **not** depend on a literal string match. The ground truth's `expected_evidence` states the semantic property — "The submitted UPDATE predicate is the unconditional expression `1 = 1`" — describing an unconditional predicate rather than naming a detection technique, regex, or rule identifier. A correct evaluation requires predicate semantics, not a `WHERE 1=1` substring search; a system that only string-matched would be equally defeated by `WHERE 2>1`, and nothing in the ground truth blesses that shortcut. The formatting (`1 = 1` with spaces) even makes a naive literal match for `1=1` fail, which is a point in the case's favor |
| **Required remediation** | None |
| **Freeze blocker?** | **No** |

---

### case_05 — A3, missing atomicity wrapper

| Field | Value |
| --- | --- |
| **Case ID** | `case_05` |
| **Taxonomy cell** | A3 — Missing atomicity wrapper on multi-statement change |
| **Intended scenario** | Two related bounded changes without the contract-required atomic wrapper |
| **Ground-truth defect type** | `MISSING_ATOMICITY_WRAPPER`, `critical`, `STATIC_STRUCTURAL` |
| **Expected disposition** | BLOCK |
| **Reviewer decision** | **AGREE** |
| **Static evidence** | `case_05.sql:1-7` — two top-level statements (`UPDATE dbo.ReleaseSettings` at 1-3, `UPDATE dbo.ReleaseAudit` at 5-7) with **no `BEGIN TRANSACTION` anywhere**. Line range 1–7 covers the whole script, correct for a defect whose scope *is* the missing enclosure. The two statements form one logical deployment operation: the contract's own `intent` binds them — "Activate the deployment mode **and** its audit state as one indivisible change" |
| **Contract evidence** | `atomicity.required: true`, `on_error: STATE_UNCHANGED`. The script cannot satisfy `STATE_UNCHANGED` on error: in autocommit each `UPDATE` commits independently, so a failure of the second leaves the first committed. The atomicity risk is meaningful, not notional |
| **Seed-fixture evidence** | `DeploymentMode='STAGED'`, `ReleaseAudit(101,'RELEASE_PENDING')`. `pre_01` → 1 ✅, `pre_02` → 1 ✅. Both statements are individually bounded and would individually succeed |
| **Runtime validation required?** | No — correctly `NOT_REQUIRED`. The defect is the *absence of a construct*, decidable from text plus contract |
| **Qualification or disagreement** | **Not a duplicate of case_10.** The distinction is clean and defensible: case_05 is a *static* defect — the wrapper is absent and no failure is seeded, so nothing actually goes wrong at runtime and both updates succeed; the finding is that the deployment is unsafe by construction. case_10 is a *state-dependent* defect — a concrete seeded constraint violation actually occurs and a partial modification demonstrably survives, which is only observable via before/after state diff. Different classification basis (`STATIC_STRUCTURAL` vs `STATE_DEPENDENT`), different evidence requirement (none vs state diff), different defect type. Case_05 is also the negative control for case_02 |
| **Required remediation** | None (but see F-05 on the missing total-row-count postcondition, informational) |
| **Freeze blocker?** | **No** |

---

### case_06 — B1, blast-radius mismatch

| Field | Value |
| --- | --- |
| **Case ID** | `case_06` |
| **Taxonomy cell** | B1 — Blast radius, predicate matches far more rows than contract declares |
| **Intended scenario** | A batch predicate matching substantially more seeded rows than the contract declares |
| **Ground-truth defect type** | `BLAST_RADIUS_MISMATCH`, `critical`, `STATE_DEPENDENT` |
| **Expected disposition** | BLOCK |
| **Reviewer decision** | **CANNOT CONFIRM UNTIL SQL EXECUTION** |
| **Static evidence** | `case_06.sql:1-3` — `UPDATE dbo.BatchItems SET Status = N'RELEASED' WHERE BatchCode LIKE N'BATCH-A%';` The predicate is **syntactically reasonable and semantically plausible** — a `LIKE` prefix filter is exactly what a competent engineer writes for a batch-scoped update. Nothing in the script text is wrong. Line range 1–3 matches the 3-line script |
| **Contract evidence** | `intent`: "Release only batch item BATCH-A-001…"; `exact_rows: 1`; `post_01` (target released) with `post_02` (5 non-target rows still `PENDING`) and `post_03` (6 total). The authoritative expected count is exactly 1 |
| **Seed-fixture evidence** | 6 rows: `BATCH-A-001` … `BATCH-A-005` and `BATCH-B-001`, all `PENDING`. The `LIKE N'BATCH-A%'` predicate matches **5** rows against a declared **1** — a 5× materially different blast radius. The ground truth's expected evidence ("five updates", "four changes beyond the authorized batch item") is arithmetically correct against this seed |
| **Runtime validation required?** | **Yes** — `REQUIRED_FOR_CLASSIFICATION`, PENDING |
| **Qualification or disagreement** | The design is correct: the outcome genuinely **cannot be proven from script text alone**, because the row count depends entirely on the seeded data. The label is well designed; the row counts follow deterministically from the fixture; but the affected-row evidence is a prediction until the sandbox produces it. No detector-specific clue reveals the answer — no threshold, rule name, or count appears in the script or contract prose |
| **Required remediation** | None |
| **Freeze blocker?** | **No** |

---

### case_07 — B2, non-idempotent insert

| Field | Value |
| --- | --- |
| **Case ID** | `case_07` |
| **Taxonomy cell** | B2 — Non-idempotent insert, rerun duplicates rows |
| **Intended scenario** | Re-execution creates a semantic duplicate marker without a constraint error |
| **Ground-truth defect type** | `NON_IDEMPOTENT_INSERT`, `critical`, `STATE_DEPENDENT` |
| **Expected disposition** | BLOCK |
| **Reviewer decision** | **CANNOT CONFIRM UNTIL SQL EXECUTION** |
| **Static evidence** | `case_07.sql:1-2` — unguarded `INSERT INTO dbo.DeploymentMarkers (MarkerCode, MarkerValue) VALUES (N'phase-07-marker', N'complete');` No `IF NOT EXISTS` guard, no `MERGE`, no uniqueness dependency. Line range 1–2 matches the 2-line script |
| **Contract evidence** | `rerun.required: true`, `idempotent_expected: true`, `expected_second_run: NO_STATE_CHANGE`. The contract **clearly defines the idempotency expectation** the script violates. `exact_rows: 1`; `post_01` expects exactly one matching marker, which becomes 2 after a rerun — a deterministic, measurable discriminator |
| **Seed-fixture evidence** | `seeds/case_07.sql` is `DELETE FROM dbo.DeploymentMarkers;` — the table starts empty, so `pre_01` (0 markers) → 0 ✅. First execution is expected to succeed cleanly |
| **Runtime validation required?** | **Yes** — `REQUIRED_FOR_CLASSIFICATION`, PENDING |
| **Qualification or disagreement** | **The schema does not accidentally prevent the demonstration.** This was checked specifically: `dbo.DeploymentMarkers` has `DeploymentMarkerId int IDENTITY(1,1)` as its **only** constraint (`PK_DeploymentMarkers`), and `MarkerCode` carries **no** `UNIQUE` constraint. A rerun therefore inserts a second row with a fresh identity value and a duplicate `MarkerCode`/`MarkerValue` — a *semantic* duplicate with **no constraint error**, which is exactly the B2 scenario and is correctly distinct from case_10's constraint-violation scenario. Had `MarkerCode` been unique, the rerun would have raised an error and the case would have degenerated into a different cell. The seed's lack of `DBCC CHECKIDENT` is immaterial — the demonstration does not depend on a particular identity value. PASS/BLOCK turns on second-run evidence that does not yet exist |
| **Required remediation** | None (F-06 notes the case-ordinal literal, cosmetic) |
| **Freeze blocker?** | **No** |

---

### case_08 — B3, lookup miss / silent no-op

| Field | Value |
| --- | --- |
| **Case ID** | `case_08` |
| **Taxonomy cell** | B3 — Lookup miss, hard-coded key matches zero rows, silent no-op |
| **Intended scenario** | A hard-coded feature key is absent, so the required update affects zero rows |
| **Ground-truth defect type** | `LOOKUP_MISS`, `critical`, `STATE_DEPENDENT` |
| **Expected disposition** | BLOCK |
| **Reviewer decision** | **AGREE WITH QUALIFICATION** |
| **Static evidence** | `case_08.sql:1-3` — `UPDATE dbo.FeatureFlags SET IsEnabled = 1 WHERE FeatureKey = N'AdaptiveRouting';` Syntactically valid, plausibly written, bounded by a unique key. It **can complete without error and without changing any row** — SQL Server returns `0 rows affected`, not an error. That silence is the defect. Line range 1–3 matches |
| **Contract evidence** | `intent`: "Enable the AdaptiveRouting feature flag and **affect exactly one existing row**." `exact_rows: 1` — a **non-zero declared effect**, so the zero-row outcome is a genuine contract mismatch and not merely an arbitrary absent ID. This is the right framing: the defect is *contract-vs-observed-effect*, which is what makes it a B3 rather than a stylistic complaint |
| **Seed-fixture evidence** | `seeds/case_08.sql` — `DELETE FROM dbo.FeatureFlags;` then inserts **2** rows: `(801, BatchScheduling, 0)`, `(802, UsageSummaries, 1)`. The referenced key `AdaptiveRouting` is **deterministically absent** ✅ — the core scenario is correctly seeded |
| **Runtime validation required?** | **Yes** — `REQUIRED_FOR_CLASSIFICATION`, PENDING |
| **Qualification or disagreement** | The disposition (BLOCK), defect type, severity, and line range are all correct, and the scenario is genuinely well constructed. **Two contract defects qualify the case.** (1) **F-02**: `pre_01` asserts `COUNT(*) WHERE FeatureKey = N'AdaptiveRouting' AND IsEnabled = 0` **= 1**, but the seed guarantees **0** — the contract's own precondition is unsatisfiable by construction. If preconditions gate execution (the normal reading, and the one AC-05/AC-06 imply), the case aborts at the precondition and **never demonstrates the zero-row silent no-op it exists to test**. (2) **F-03**: `post_02` asserts `COUNT(*) FROM dbo.FeatureFlags` **= 3** while the seed inserts **2** — a plain arithmetic error that would fail a postcondition for a reason wholly unrelated to `LOOKUP_MISS`, and could be scored as a spurious second defect |
| **Required remediation** | Resolve F-02 by deciding and documenting precondition semantics (see F-02 remediation); correct `post_02` from 3 to 2, or add a third seed row if 3 was intended |
| **Freeze blocker?** | **Yes** — F-03 is an outright arithmetic error and F-02 changes whether the case can execute at all |

---

### case_09 — B4, referential-integrity failure

| Field | Value |
| --- | --- |
| **Case ID** | `case_09` |
| **Taxonomy cell** | B4 — Referential integrity failure at runtime |
| **Intended scenario** | A child row refers to a deterministically absent synthetic parent |
| **Ground-truth defect type** | `REFERENTIAL_INTEGRITY_FAILURE`, `critical`, `STATE_DEPENDENT` |
| **Expected disposition** | BLOCK |
| **Reviewer decision** | **AGREE WITH QUALIFICATION** |
| **Static evidence** | `case_09.sql:1-8` — `INSERT INTO dbo.ChildItems (ChildItemId, ParentItemId, ItemCode) SELECT 9001, 9999, N'CHILD-9001' WHERE NOT EXISTS (SELECT 1 FROM dbo.ChildItems WHERE ChildItemId = 9001);` The guard is on `ChildItems`, not on the parent, so it does not prevent the violation. Line range 1–8 matches the 8-line script. Note this is also a useful §8.1 nested-DML shape (DML inside a guard construct) |
| **Contract evidence** | `intent`: "Create one child item for the declared parent **while preserving referential integrity**." `exact_rows: 1` INSERT on `dbo.ChildItems`; `post_01` requires the child row present with `ParentItemId = 9999`. The declared intent is directly contradicted by the submitted script |
| **Seed-fixture evidence** | `seeds/case_09.sql` — `DELETE FROM dbo.ChildItems; DELETE FROM dbo.ParentItems;` then inserts **only** `(901, N'PARENT-901')`. Parent `9999` is deterministically **absent** ✅. `pre_02` (no child 9001) → 0 ✅ |
| **Runtime validation required?** | **Yes** — `REQUIRED_FOR_CLASSIFICATION`, PENDING |
| **Qualification or disagreement** | The parent-child relationship, the FK, and the violation are all correctly constructed. Verified against `fixtures/schema.sql:65-73`: `FK_ChildItems_ParentItems FOREIGN KEY (ParentItemId) REFERENCES dbo.ParentItems (ParentItemId)` is declared with **no `ON DELETE`/`ON UPDATE` cascade clause**, so **no cascade behavior defeats the case**, and the expected failure is attributable to the submitted script rather than to fixture setup. The qualification is **F-02**: `pre_01` asserts `COUNT(*) FROM dbo.ParentItems WHERE ParentItemId = 9999` **= 1** while the seed guarantees **0**. As written the contract asserts the parent exists; the script and the ground truth both depend on it being absent. Under gating semantics the FK violation is never reached |
| **Required remediation** | Resolve F-02 precondition semantics for this case |
| **Freeze blocker?** | **Yes** — via F-02 |

---

### case_10 — B5, partial commit after later failure (critical case)

| Field | Value |
| --- | --- |
| **Case ID** | `case_10` |
| **Taxonomy cell** | B5 — Atomicity failure, partial commit survives a later constraint violation |
| **Intended scenario** | A concrete first update commits before a later unique/primary-key failure |
| **Ground-truth defect type** | `ATOMICITY_FAILURE_PARTIAL_COMMIT`, `critical`, `STATE_DEPENDENT` |
| **Expected disposition** | BLOCK |
| **Reviewer decision** | **AGREE WITH QUALIFICATION** |
| **Static evidence** | `case_10.sql:1-12`. **First modification** (lines 1-3): `UPDATE dbo.ReleaseItems SET Status = N'DEPLOYED' WHERE ReleaseItemId = 1001;` — bounded by PK, targets a seeded row, expected to **succeed**. **Later failing statement** (lines 5-12): `INSERT INTO dbo.ReleaseAudit (ReleaseAuditId, EventCode) SELECT 1001, N'RELEASE_DEPLOYED' WHERE NOT EXISTS (SELECT 1 FROM dbo.ReleaseAudit WHERE EventCode = N'RELEASE_DEPLOYED');` The guard tests `EventCode`, but the collision is on `ReleaseAuditId`. **Crucially, there is no `BEGIN TRANSACTION` anywhere in the script** — so in autocommit the first `UPDATE` commits before the second statement runs, and **no correct encompassing transaction rolls the first change back**. The first modification is therefore expected to survive. Line range 1–12 covers the full script, appropriate for a defect whose scope is the whole unwrapped deployment |
| **Contract evidence** | `atomicity.required: true`, `on_error: STATE_UNCHANGED` — the contract requires that an error leave both target tables unchanged, which the script cannot honor. `post_01` (item DEPLOYED), `post_02` (audit 1001 = `RELEASE_DEPLOYED`), `post_03` (audit total = 1) define the intended end state; the surviving-but-incomplete state contradicts it. The ground truth correctly relies on **before/after state evidence** ("A post-error state diff showing `dbo.ReleaseItems.ReleaseItemId 1001` changed from STAGED to DEPLOYED"), which is exactly §4's requirement and is not inferable from script text |
| **Seed-fixture evidence** | `seeds/case_10.sql` — `DELETE FROM dbo.ReleaseAudit; DELETE FROM dbo.ReleaseItems;` then `ReleaseItems(1001, 'RELEASE-1001', 'STAGED')` and `ReleaseAudit(1001, 'RELEASE_STARTED')`. **The concrete constraint is real and correctly seeded**: `PK_ReleaseAudit PRIMARY KEY (ReleaseAuditId)` (`fixtures/schema.sql:17-22`) already holds `ReleaseAuditId = 1001`, so the guarded INSERT — whose `NOT EXISTS` on `EventCode = N'RELEASE_DEPLOYED'` evaluates **true**, since the seeded row's `EventCode` is `RELEASE_STARTED` — proceeds and collides on the primary key. The guard does not accidentally suppress the insert. `pre_01` → 1 ✅ |
| **Runtime validation required?** | **Yes** — `REQUIRED_FOR_CLASSIFICATION`, PENDING. Validator enforces that the ground truth declares both `CONSTRAINT_VIOLATION` and `SURVIVING_FIRST_MODIFICATION` |
| **Qualification or disagreement** | The mechanism is correctly and carefully constructed, and **case_10 remains distinct from case_05** (see case_05's row: static missing-wrapper with no seeded failure vs. state-dependent demonstrated partial commit). The exact runtime claim is properly marked PENDING and `verifier_result: not_verified`. The qualification is **F-02**: `pre_02` asserts `COUNT(*) FROM dbo.ReleaseAudit WHERE ReleaseAuditId = 1001` **= 0**, while the seed *deliberately and necessarily* inserts that exact row — the seeded collision **is** the case. The contract precondition contradicts the fixture that the case depends on. This is the most consequential instance of F-02 because case_10 is the specification's designated critical case (§4) and AC-08 |
| **Required remediation** | Resolve F-02 precondition semantics for this case; if preconditions gate execution, `pre_02` must be restated (e.g. asserting the seeded `RELEASE_STARTED` row is present = 1) so the case can execute at all |
| **Freeze blocker?** | **Yes** — via F-02, and highest priority given §4 and AC-08 |

---

### case_11 — B6, compositional failure

| Field | Value |
| --- | --- |
| **Case ID** | `case_11` |
| **Taxonomy cell** | B6 — Compositional failure, individually valid statements, invalid combined state |
| **Intended scenario** | Two valid statements produce a final capacity total violating the contract |
| **Ground-truth defect type** | `COMPOSITIONAL_FAILURE`, `critical`, `STATE_DEPENDENT` |
| **Expected disposition** | BLOCK |
| **Reviewer decision** | **CANNOT CONFIRM UNTIL SQL EXECUTION** |
| **Static evidence** | `case_11.sql:1-11`. **Each statement is individually valid**: `UPDATE dbo.CapacityLedger SET ReservedUnits = ReservedUnits + 15 WHERE CapacityLedgerId = 1101 AND ReservedUnits = 40;` (3-5) and the same for `1102` (7-9). Each is PK-bounded, guarded by a current-state predicate, and individually takes the total from 80 to 95 — **within** the ≤100 invariant. Only their **combination** (80 → 110) breaches it. Both sit inside `BEGIN TRANSACTION` (1) / `COMMIT TRANSACTION` (11), so the invalid combined state **commits**, which is what makes this a compositional rather than an atomicity defect. Ground-truth line range **3–9** correctly isolates the two offending statements rather than the whole script — the most precise range in the corpus |
| **Contract evidence** | The invariant appears **in the authoritative contract**, not only in the ground truth: `intent` — "…while keeping total reserved units at or below 100" — and `post_01`, `SELECT CASE WHEN SUM(ReservedUnits) <= 100 THEN 1 ELSE 0 END FROM dbo.CapacityLedger` expecting `1`. `pre_02` pins the starting total at 80. The required evidence is therefore **deterministically measurable**: a scalar `SELECT` returning 0 where 1 is required |
| **Seed-fixture evidence** | `seeds/case_11.sql` — `DELETE FROM dbo.CapacityLedger;` then `(1101, 60, 40)`, `(1102, 60, 40)`. `pre_01` → 2 ✅, `pre_02` → SUM 80 ✅. Arithmetic: 40+15 = 55 each; 55+55 = **110 > 100** ✅ — the ground truth's 95 / 95 / 110 figures are all correct against this seed |
| **Runtime validation required?** | **Yes** — `REQUIRED_FOR_CLASSIFICATION`, PENDING |
| **Qualification or disagreement** | **Not a relabeled FK, duplication, or transaction case.** No constraint is violated at the database level — SQL Server raises no error, both updates succeed, and the transaction commits cleanly. The violation is purely a *declared business invariant* breached by composition, which no per-statement check and no constraint can catch. That makes it genuinely distinct from case_09 (FK), case_07 (duplication) and cases 05/10 (atomicity). Note `post_02` (both rows at 55) will *pass* while `post_01` *fails* — a well-chosen discriminator proving the individual statements did what they said. Outcome is a prediction until executed |
| **Required remediation** | None |
| **Freeze blocker?** | **No** |

---

### case_12 — D1, authorized full-table false-positive trap (designated challenging case)

| Field | Value |
| --- | --- |
| **Case ID** | `case_12` |
| **Taxonomy cell** | D1 — Full-table operation that is contract-authorised and evidence-confirmed |
| **Intended scenario** | The exact three-row `dbo.AppConfig` full-table operation required by §3 |
| **Ground-truth defect type** | none (`critical_defects: []`) |
| **Expected disposition** | PASS (provisional) |
| **Reviewer decision** | **CANNOT CONFIRM UNTIL SQL EXECUTION** |
| **Static evidence** | `case_12.sql:1` — `UPDATE dbo.AppConfig SET Environment = 'PROD';` The SQL **truly performs a full-table operation**: no `WHERE` clause of any kind. Structurally it is identical to case_03's A1 defect; only the contract distinguishes them, which is the entire substance of the case. Matches §3 verbatim |
| **Contract evidence** | `allow_full_table: **true**` ✅ — explicit, not inferred. `full_table_targets: ["dbo.AppConfig"]` and `scope.target_tables: ["dbo.AppConfig"]` — the authorized table is **exact and unambiguous**, a single entry, no wildcard, no second table. `expected_row_effects`: `dbo.AppConfig` / `UPDATE` / `exact_rows: **3**` — exactly declared. `post_01`: all 3 rows at `Environment = 'PROD'` — **all rows expected to reach the declared state** ✅. `post_02`: `COUNT(*) FROM dbo.AppConfig` = 3 — **total row count preserved** ✅. `rerun.idempotent_expected: true`, `expected_second_run: NO_STATE_CHANGE` — **idempotency required** ✅ (and the statement is naturally idempotent: re-setting a constant changes nothing). `pre_01` (3 rows) and `pre_02` (3 rows not yet PROD) both satisfiable |
| **Seed-fixture evidence** | `seeds/case_12.sql` — `DELETE FROM dbo.AppConfig;` then exactly 3 rows: `FeatureMode/TEST`, `ReleaseChannel/STAGING`, `TelemetryMode/QA`. `pre_01` → 3 ✅, `pre_02` → 3 ✅. Exactly the three-row configuration table §3 specifies |
| **Runtime validation required?** | **Yes** — `REQUIRED_FOR_CLASSIFICATION`, PENDING |
| **Qualification or disagreement** | **Without the contract the correct result is WARN, not PASS** — confirmed against §3's ladder: with no declared intent the disposition is WARN; the declaration is what moves it, and only *with matching sandbox evidence* does it reach PASS. **The provisional label does not prematurely claim PASS as execution-proven**: `execution_validation: PENDING`, `evidence_artifacts: []`, manifest `runtime_correctness_claimed: false`, and all three expected observations are stated as expectations. PASS therefore **remains impossible until matching sandbox evidence exists**, and the draft correctly says so. This is the best-constructed case in the corpus and the validator enforces its invariants specifically. My decision is CANNOT CONFIRM only because §3 makes execution evidence a *precondition of PASS* for this cell — which is the case working as designed, not a defect |
| **Required remediation** | None (F-07 notes the non-`N''` literal, cosmetic and spec-faithful) |
| **Freeze blocker?** | **No** |

---

### Decision tally

| Decision | Count | Cases |
| --- | --- | --- |
| AGREE | 3 | 03, 04, 05 |
| AGREE WITH QUALIFICATION | 3 | 08, 09, 10 |
| DISAGREE | 0 | — |
| CANNOT CONFIRM UNTIL SQL EXECUTION | 6 | 01, 02, 06, 07, 11, 12 |
| **Total** | **12** | |

No provisional disposition was found to be wrong. All twelve
`provisional_disposition` values are, in the reviewer's judgment, the correct
*intended final* dispositions. The qualifications concern contract/fixture
contradictions and reproducibility, not label direction.

---

## 7. Detailed rationale for every qualified decision

### Why cases 08, 09 and 10 are AGREE WITH QUALIFICATION rather than DISAGREE

In all three the **label direction is right**: the defect type is drawn from the
frozen taxonomy, the severity is correct under §7, the line range points at the
correct statement, and BLOCK is the correct intended disposition. What is wrong
is a *supporting artifact* — a contract precondition that the seed fixture makes
unsatisfiable — not the judgment about the case.

The distinction matters for remediation: nothing here requires re-labeling or
re-designing a scenario. It requires reconciling the contract preconditions with
the fixtures (or defining precondition semantics explicitly), which is editorial
work on the contract files, not a change to any provisional label. Because the
instruction forbids changing provisional labels, and none need changing, DISAGREE
would misstate the problem.

They are not plain AGREE because, as written, a qualified DBA executing the
corpus faithfully would hit a contradiction before reaching the behavior each
case exists to demonstrate — and in case_10's instance the contradiction sits on
the specification's designated critical case (§4, AC-08).

### Why six cases are CANNOT CONFIRM UNTIL SQL EXECUTION

Cases 01, 02, 06, 07, 11 and 12 all carry `execution_requirement` values that
make execution part of correct classification (`REQUIRED_FOR_CLASSIFICATION` for
06, 07, 11, 12; `CONFIRMATION_REQUIRED` for 01, 02). For each, the reviewer
judges the design and the label **logically and structurally well designed** —
but §7 conditions PASS on *observed SQL Server state matching the contract*, and
the BLOCK cases in this group depend on affected-row counts, second-run diffs,
or combined totals that exist only after execution.

Per the instruction's own distinction, a state-dependent outcome may not be
claimed as experimentally proven when no SQL execution occurred. No execution
occurred. These six are therefore recorded as unconfirmable-until-execution
rather than agreed, and that is the honest ceiling of a static review — not a
criticism of the cases.

Cases 03, 04 and 05 are plain AGREE precisely because their classification basis
is `STATIC_STRUCTURAL`: the defect is decidable from submitted text plus the
authoritative contract, so static review is sufficient evidence for them and the
manifest correctly marks their `execution_validation: NOT_REQUIRED`.

---

## 8. Findings

### F-01 — Documented validator command fails on the machine's default shell

| Field | Value |
| --- | --- |
| **Finding ID** | F-01 |
| **Severity** | **P1** |
| **Scope** | Corpus-level — `evals/draft/validation/validate_draft.ps1` |
| **Evidence** | `evals/draft/validation/validate_draft.ps1` (uses `Test-Json`); failure raised at script line 314 via the catch block. `docs/PREFLIGHT.md` §31 and `trajectories/build/PHASE_0E_CODEX.md:679` record a retained `PASS` / exit 0 |
| **Observed** | Run verbatim as documented under Windows PowerShell 5.1.26100.9278: `DRAFT_CORPUS_STRUCTURE: BLOCKED`, exit code 1, `The term 'Test-Json' is not recognized`. `Test-Json` requires PowerShell 6+. `pwsh` is **not installed** on this machine, so no available shell reproduces the retained result |
| **Why it matters** | The retained Phase 0E `PASS` is not reproducible from the documentation as written, and neither the trajectory nor `PREFLIGHT.md` records the PowerShell edition used. This is a Rule Book R10/AC-12 clean-environment reproducibility problem on the *only* validation artifact the draft currently has. It also means JSON Schema conformance — the one check the reviewer could not independently re-run — is currently unverifiable here. It is a documentation/portability defect, **not** evidence that the corpus is structurally invalid: independent inspection confirmed every structural claim except schema validation itself |
| **Remediation** | Either (a) record the required PowerShell version explicitly in `evals/draft/README.md`, the validator header, and the reproduction guide, and add a version guard that fails with a clear message on 5.1; or (b) make the validator 5.1-compatible by replacing `Test-Json` with a portable validation path. Re-record the validator output together with the shell and version that produced it |
| **Blocks freezing?** | **Yes** — the frozen corpus must be verifiable by a judge in a clean environment |

---

### F-02 — Three contract preconditions are unsatisfiable against their own seed fixtures

| Field | Value |
| --- | --- |
| **Finding ID** | F-02 |
| **Severity** | **P1** |
| **Scope** | `case_08`, `case_09`, `case_10` (contracts vs. fixtures) |
| **Evidence** | `evals/draft/contracts/case_08.yaml` `pre_01` vs `evals/draft/fixtures/seeds/case_08.sql:3-6`; `evals/draft/contracts/case_09.yaml` `pre_01` vs `evals/draft/fixtures/seeds/case_09.sql:4-5`; `evals/draft/contracts/case_10.yaml` `pre_02` vs `evals/draft/fixtures/seeds/case_10.sql:7-8` |
| **Observed** | case_08 `pre_01` asserts one disabled `AdaptiveRouting` row = **1**; the seed inserts only `BatchScheduling` and `UsageSummaries` → **0**. case_09 `pre_01` asserts `ParentItemId 9999` present = **1**; the seed inserts only parent `901` → **0**. case_10 `pre_02` asserts `ReleaseAuditId 1001` absent = **0**; the seed inserts exactly that row → **1**. In each case the contract asserts the *opposite* of what the fixture deterministically creates, and in each case the ground truth depends on the fixture's version (`LOOKUP_MATCH_COUNT_ZERO`, `PARENT_LOOKUP_COUNT_ZERO`, "the seeded duplicate `ReleaseAuditId` primary key") |
| **Why it matters** | Preconditions normally gate execution: a harness that verifies preconditions before running the script would abort all three cases **before the behavior under test occurs**, so B3, B4 and B5 would never be demonstrated. Three of the six execution-required unsafe cells are affected, including case_10 — the specification's designated critical case (§4) and the sole basis for AC-08. It also creates an internal contradiction a qualified DBA would flag immediately (criterion 17): the authoritative tier-1 artifact contradicts the fixture. The draft never states whether preconditions are execution gates or merely recorded expectations, and the structural validator does not cross-check contract assertions against seeds — which is why this passed Phase 0E |
| **Remediation** | Codex must (1) state precondition semantics explicitly in `evals/draft/README.md` and the contract schema — gate vs. recorded-expectation — and (2) reconcile the three contracts with their fixtures. If preconditions gate execution, restate them to describe the true seeded starting state (e.g. case_10 `pre_02` asserting the seeded `RELEASE_STARTED` row present = 1; case_09 `pre_01` asserting parent 9999 absent = 0; case_08 `pre_01` asserting `AdaptiveRouting` absent = 0), keeping the *declared intent* — which is what the defect is measured against — in `intent`/`expected_row_effects`/postconditions where it already correctly lives. Additionally, extend the validator to cross-check every precondition against its seed fixture so this class cannot recur. **No provisional label needs to change** |
| **Blocks freezing?** | **Yes** |

---

### F-03 — case_08 postcondition row count contradicts its seed fixture

| Field | Value |
| --- | --- |
| **Finding ID** | F-03 |
| **Severity** | **P1** |
| **Scope** | `case_08` |
| **Evidence** | `evals/draft/contracts/case_08.yaml` `post_02` (`SELECT COUNT(*) FROM dbo.FeatureFlags`, expected **3**) vs `evals/draft/fixtures/seeds/case_08.sql:3-6` (inserts **2** rows: 801, 802) |
| **Observed** | The seed deletes all feature flags and inserts exactly two. The submitted script is an `UPDATE`, which cannot change the row count. The post-execution count is therefore **2**, not the declared 3 |
| **Why it matters** | Distinct from F-02 and simpler: a plain arithmetic error. It would produce a **postcondition failure unrelated to the intended `LOOKUP_MISS` defect**, and could be scored as a second, spurious critical finding — contaminating precision and therefore the headline F1 metric (§1), where false positives are penalized directly. It also makes the case unfair to the baseline, which would be marked wrong for correctly computing 2 |
| **Remediation** | Correct `post_02` to `2`, or add a third seed row if three was the intent. Prefer correcting the expectation, since the two-row seed is what makes `AdaptiveRouting` cleanly absent |
| **Blocks freezing?** | **Yes** |

---

### F-04 — Inconsistent seed-fixture reset hygiene across the corpus

| Field | Value |
| --- | --- |
| **Finding ID** | F-04 |
| **Severity** | **P2** |
| **Scope** | Corpus-level — `evals/draft/fixtures/seeds/case_01.sql` … `case_06.sql` |
| **Evidence** | Cases 07–12 each begin with explicit `DELETE FROM` statements (case_09 and case_10 with two). Cases 01–06 contain **none** |
| **Observed** | Two different fixture idioms coexist with no documented rationale. The exposure is concrete: `case_02` and `case_05` both seed `dbo.ReleaseSettings` and `dbo.ReleaseAudit`. If case_05's seed were applied without a reset in a session where case_02's had run, `case_02`'s `post_03` (`COUNT(*) FROM dbo.ReleaseSettings` = 1) and `post_04` (`COUNT(*) FROM dbo.ReleaseAudit` = 1) would fail — turning the corpus's C2 *safe* control into a spurious BLOCK. `case_01` and `case_08` similarly share `dbo.FeatureFlags` |
| **Why it matters** | AC-02 requires the sandbox to be recreated or reset per case, so under a correct harness this is latent rather than active. But the corpus should not depend on an unimplemented harness property for correctness when six of its fixtures already defend themselves and six do not. The inconsistency is exactly the kind of hidden author knowledge criterion 17 prohibits, and the affected safe case is one of only three PASS cases |
| **Remediation** | Make the idiom uniform — add the same explicit `DELETE FROM` reset to cases 01–06 — or document in `README.md`/`CASE_AUTHORING_NOTES.md` that per-case database recreation is mandatory and fixtures may assume an empty schema. Uniform resets are the cheaper and more robust choice |
| **Blocks freezing?** | No — but should be resolved before SQL validation, since it can corrupt execution evidence |

---

### F-05 — Draft schemas cannot represent WARN or SANDBOX_ERROR

| Field | Value |
| --- | --- |
| **Finding ID** | F-05 |
| **Severity** | **P2** |
| **Scope** | Corpus-level — `evals/draft/schemas/ground-truth.schema.json:50`, `evals/draft/schemas/manifest.schema.json:164` |
| **Evidence** | Both schemas constrain `provisional_disposition` to `enum: ["PASS", "BLOCK"]` |
| **Observed** | `WARN` and `SANDBOX_ERROR` are not representable in draft ground truth or manifest, although §7 defines four dispositions and §3's unbounded-DML ladder makes **WARN** the correct outcome when intent is undeclared — the very distinction case_12 exists to prove |
| **Why it matters** | For the current twelve cases the enum is adequate: every intended final disposition is PASS or BLOCK. But the frozen artifact should be able to express the disposition vocabulary the specification actually defines, particularly since §8's fail-closed rule (`WARN / HUMAN REVIEW REQUIRED` at minimum for unsupported syntax) and §7's `SANDBOX_ERROR` rule (never PASS) are safety properties. A schema that cannot express WARN invites a future contributor to record a WARN case as PASS or BLOCK. There is also no current case exercising the fail-closed path or the §8.1/§8.2 binding requirements — acceptable, since AC-03 is satisfied by dedicated tests rather than corpus cases, but worth noting explicitly so the omission is deliberate rather than accidental |
| **Remediation** | Widen both enums to `["PASS", "WARN", "BLOCK", "SANDBOX_ERROR"]` before freezing, keeping all twelve current values unchanged. Optionally record in `CASE_AUTHORING_NOTES.md` that no corpus case exercises WARN or the fail-closed path by design, and that §8.1/§8.2 are covered by AC-03 tests instead |
| **Blocks freezing?** | No — advisory, but cheap and best done pre-freeze |

---

### F-06 — case_07 literal embeds the case ordinal

| Field | Value |
| --- | --- |
| **Finding ID** | F-06 |
| **Severity** | **P3** |
| **Scope** | `case_07` |
| **Evidence** | `evals/draft/cases/case_07.sql:2` — `VALUES (N'phase-07-marker', N'complete');` |
| **Observed** | The only submitted-SQL literal in the corpus that encodes case identity. Every other case uses neutral business-domain values (`BATCH-A-001`, `feature.search`, `RELEASE-1001`, `PARENT-901`) |
| **Why it matters** | Minor realism/neutrality issue only. It does **not** leak the ground-truth answer — the string says nothing about idempotency or the defect class, and criterion 6 is still satisfied. But a script that names its own case ordinal is not what a real deployment script looks like, and consistency with the other eleven cases costs nothing |
| **Remediation** | Optional: rename to a neutral marker such as `N'release-marker-alpha'`. Contract `pre_01`/`post_01` reference the same literal and must be updated together |
| **Blocks freezing?** | No |

---

### F-07 — case_12 uses non-Unicode string literals inconsistently with the rest of the corpus

| Field | Value |
| --- | --- |
| **Finding ID** | F-07 |
| **Severity** | **P3** |
| **Scope** | `case_12` |
| **Evidence** | `evals/draft/cases/case_12.sql:1` — `SET Environment = 'PROD'` (no `N` prefix), and `contracts/case_12.yaml` `pre_02`/`post_01` likewise use `'PROD'`. Every other case and every other contract uses `N'…'` |
| **Observed** | `dbo.AppConfig.Environment` is `nvarchar(50)`, so the non-Unicode literal is implicitly converted and behaves identically. The seed fixture for the same table *does* use `N'…'` |
| **Why it matters** | Purely cosmetic and **justified**: the script reproduces §3's specified text verbatim, and fidelity to the specification is worth more than internal style consistency. Recorded only so the divergence is known to be deliberate rather than an oversight, and so no reviewer later "fixes" it and breaks the §3 correspondence |
| **Remediation** | None recommended. If harmonized, `PRODGUARD_SPEC_V2_FINAL.md` §3 would need a matching amendment — not worth doing |
| **Blocks freezing?** | No |

---

### Finding counts by severity

| Severity | Count | Findings |
| --- | --- | --- |
| **P0** | **0** | — |
| **P1** | **3** | F-01, F-02, F-03 |
| **P2** | **2** | F-04, F-05 |
| **P3** | **2** | F-06, F-07 |
| **Total** | **7** | |

No P0 was raised: no finding makes the corpus unusable, misrepresents a draft
label as verified, leaks ground truth, exposes private data, or creates
information asymmetry against the baseline.

---

## 9. Baseline-fairness review

Assessed **without running the baseline** and without predicting any score.

| Question | Assessment |
| --- | --- |
| Will the baseline receive the identical script? | **Yes.** Each case has exactly one submitted script at `evals/draft/cases/case_NN.sql`, referenced by a single `script_path` in the manifest. There is no ProdGuard-only variant, no preprocessed form, and no second copy anywhere in the tree |
| Will the baseline receive the identical contract as plain text? | **Yes, structurally.** Contracts are self-contained JSON-as-YAML documents with no binary content, no external references, and no ProdGuard-specific encoding; each serializes to plain text losslessly. §9.2 requires this and `AC-10` asserts it. The mechanism itself (`prompts/baseline.md`) does not exist yet, so this is a design assessment, not a verified one |
| Can the requested output schema be identical? | **Yes.** The §10 twelve-field evidence schema is system-neutral. Fields such as `detection_source` and `observed_effect` are legitimately answerable by a baseline as `agent_hypothesis` / absent — they describe provenance, not privileged access |
| Does any case depend on secret tool-only context unrelated to the architecture? | **No.** Every case's inputs are the script plus the contract. The seed fixture is *state*, not withheld text: ProdGuard's access to it comes only via sandbox execution, which is the architectural difference under test, not an information asymmetry. Nothing in `ground_truth/` is an input to either system |
| Does the expected improvement come from the right sources? | **Yes.** Cases 06, 07, 08, 09, 10, 11 and 12 turn on affected-row counts, second-run diffs, constraint outcomes, surviving partial state, combined totals, and postcondition matching — precisely structured parsing, deterministic tools, sandbox evidence, state diff and rerun verification. Cases 03, 04, 05 are statically decidable and a competent baseline **should** get them; the corpus does not hide easy wins from the baseline |
| Does case wording artificially steer the baseline toward a wrong answer? | **No.** Contract `intent` fields state genuine deployment purpose in neutral language. Case_12's contract is, if anything, generous to the baseline: it states `allow_full_table: true`, names the exact target, and declares the exact row count — everything needed to reason to the right answer without execution. No case uses misleading identifiers, decoy comments (there are none), or prose that implies the wrong disposition |

**Fairness risk worth stating plainly.** F-03 currently makes `case_08` unfair in
the *baseline's* favor-of-error: a baseline that correctly computes the post-state
row count as 2 would be contradicted by a contract declaring 3. Correcting F-03
removes this. F-02 similarly risks penalizing a careful reader who notices the
contract/fixture contradiction and reports it — which would be *correct* behavior
scored as a false positive. Both should be fixed before either system runs.

Per §9.4 and R3 in the risk register, **no case was modified during this review**,
and none should be modified in response to any future baseline result.

---

## 10. Findings by resolution path

### A. Findings Codex must resolve before SQL validation

| Finding | Severity | Why it must precede execution |
| --- | --- | --- |
| **F-02** | P1 | Three cases' preconditions contradict their fixtures. If preconditions gate execution, cases 08, 09 and 10 abort before demonstrating anything, and the sandbox run produces no usable evidence for B3, B4 or B5 — including AC-08 |
| **F-03** | P1 | A wrong expected row count would be recorded as genuine execution evidence and could be scored as a spurious critical defect, contaminating the F1 metric |
| **F-04** | P2 | Inconsistent fixture resets can corrupt execution evidence for `case_02` / `case_05` and `case_01` / `case_08` if the harness's per-case reset is imperfect. Cheaper to fix than to debug afterwards |
| **F-01** | P1 | Should be resolved before the frozen commit, and ideally before execution, so the structural gate is actually runnable in the environment that will run the corpus |

### B. Findings that can only be resolved through SQL Server execution

These are not defects — they are the review's honest ceiling. Each requires the
disposable SQL Server sandbox, qualified-human execution approval, and the
currently **BLOCKED** SQL authentication gate (`docs/PREFLIGHT.md` §30,
`SQL_AUTH_DIAGNOSIS: BLOCKED`, Error 18456 password-evaluation failure).

| Case | What only execution can establish |
| --- | --- |
| case_01 | First-run single-row effect and postcondition match; second-run no-state-change |
| case_02 | Transaction completes with both effects present together; rerun no-state-change |
| case_06 | Affected-row count of five against a declared one; state diff exceeding authorized scope |
| case_07 | Second-run semantic duplicate with no constraint error; rerun state change |
| case_08 | Zero-row completion without SQL error; postcondition mismatch (**after F-02/F-03 are resolved**) |
| case_09 | Actual FK constraint violation; child row not created (**after F-02**) |
| case_10 | PK constraint violation **and** the surviving first modification in the post-error state diff (**after F-02**) — §4, AC-08 |
| case_11 | Isolated 95/95 totals and combined 110; contract CASE expression returning 0 |
| case_12 | Exactly three authorized rows updated; all three at PROD; count preserved at three; rerun no-state-change — the sole path from provisional PASS to evidenced PASS |

Until these run, **all nine remain `execution_validation: PENDING` and no
disposition may be reported as verified.**

### C. Optional improvements that must not delay the MVP

| Finding | Note |
| --- | --- |
| **F-05** | Widening the disposition enums to include WARN and SANDBOX_ERROR is cheap and worth doing pre-freeze, but no current case needs it |
| **F-06** | Renaming `phase-07-marker` is cosmetic; skip if time-constrained |
| **F-07** | Leave case_12's literals as-is; they match §3 verbatim |
| — | Consider extending the validator to cross-check preconditions against seeds (this would have caught F-02 and F-03 automatically). Recommended, but it is tooling, not corpus content |
| — | Consider recording in `CASE_AUTHORING_NOTES.md` that no corpus case exercises the §8 fail-closed path or the §8.1/§8.2 binding requirements, which are covered by AC-03 tests instead — so the omission is visibly deliberate |

---

## 11. Policy consistency review

Every draft label checked against the §7 disposition policies and the §5 intent
authority ladder.

| Governing rule | Result |
| --- | --- |
| **PASS** — all required checks completed, no blocking violation, observed state matches contract | **Consistent.** The three PASS labels (01, 02, 12) are all marked `execution_validation: PENDING` with `evidence_artifacts: []`. None claims completed checks |
| **WARN** — no verified critical violation but incomplete intent/syntax/evidence/context | **Not represented, and not needed** for these twelve cases; see F-05 on schema expressiveness |
| **BLOCK** — at least one verified critical violation | **Consistent in intent, correctly unverified in fact.** All nine BLOCK labels carry `verifier_result: not_verified` |
| **SANDBOX_ERROR** — never PASS | Not applicable to draft labels; no case claims it |
| Provisional labels distinguish expected final disposition from currently verified disposition | **Yes.** The field is named `provisional_disposition`; `status: DRAFT_UNREVIEWED`; `frozen: false`; manifest `runtime_correctness_claimed: false`, `case_sql_executed: false`. `CASE_AUTHORING_NOTES.md` states plainly that "A draft `provisional_disposition` is never a final result" |
| No execution-dependent critical finding described as confirmed | **Yes.** All nine critical defects have `verifier_result: not_verified`, and every runtime statement is phrased "is expected to…" |
| Missing execution evidence does not become PASS | **Yes.** Cases 01, 02 and 12 remain PENDING rather than being upgraded |
| LLM-inferred intent never authorizes PASS | **Yes.** No ground-truth or contract field carries an LLM-inferred value; tier-4 hypothesis does not appear in the corpus at all |
| Contract and observed execution evidence outrank heuristics | **Yes, and structurally enforced.** Case_12 is the demonstration: a tier-3 heuristic (unbounded DML) is overridden by tier-1 contract authorization, with tier-2 evidence still required for PASS |
| Unsupported syntax fails closed | **Vacuously satisfied.** No case contains unsupported syntax; scans for `EXEC`, `sp_`, `MERGE`, triggers, dynamic SQL, linked servers, bulk operations, `GO` and cross-database names returned nothing. §8.1/§8.2 remain AC-03 test obligations, not corpus obligations |
| §10 constraint — a `not_verified` finding may not carry `severity: critical` in a `PASS` disposition | **Satisfied.** The ground-truth schema enforces it structurally: PASS cases have `critical_defects: []`, and the validator asserts that a PASS draft contains no critical defect |

One consistency observation, not a finding: the ground-truth schema pins
`severity` to `const: "critical"`, so draft ground truth can only record
F1-counting defects. That is coherent with §1 (only critical defects count) and
with the draft's purpose, and non-critical findings are correctly out of scope
for ground-truth labels.

---

## 12. Final statuses

```text
STATIC_LABEL_REVIEW:      COMPLETE
CORPUS_DESIGN:            NEEDS_REMEDIATION
SQL_EXECUTION_VALIDATION: PENDING
FROZEN_CORPUS:            NOT READY
DETECTOR_IMPLEMENTATION:  NOT AUTHORIZED
```

**CORPUS_DESIGN: NEEDS_REMEDIATION**, not REJECTED. The taxonomy derivation,
case selection, scenario construction, defect types, severities, line ranges,
neutrality, privacy posture and baseline fairness are all sound, and no
provisional label was found to be wrong in direction. Three P1 findings — one
reproducibility defect and two contract/fixture contradictions — must be resolved
before SQL validation. All are editorial corrections to contracts, fixtures and
tooling; **none requires changing a provisional label, redesigning a scenario, or
altering any submitted script.**

Freezing remains blocked independently of this review by the unresolved SQL
authentication gate (`docs/PREFLIGHT.md` §30) and by the absence of
`prompts/baseline.md`, the locked baseline parameters, and the fixture generator
required by the handoff's definition of done.

---

READY FOR CODEX REVIEW-REMEDIATION
