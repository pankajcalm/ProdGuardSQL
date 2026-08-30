# ProdGuard SQL — Phase R1 Claude Code review trajectory

**Recorded:** 2026-08-30 (America/New_York)
**Workspace:** `C:\DEV\ProdGuardSQL`
**Agent:** Claude Code (Opus 5)
**Phase:** R1 — independent draft label audit
**Result:** REVIEW COMPLETE — `READY FOR CODEX REVIEW-REMEDIATION`

This is a sanitized review record. It contains no API-key value, SQL-password
value, authorization header, or private data. It contains no private
chain-of-thought — only instructions received, commands run, tool output,
decisions, and rationale. No tool output below is invented.

---

## 1. Exact instruction received

~~~text
You are the independent-model reviewer for the ProdGuard SQL draft
evaluation corpus.

Open and work only in:

C:\DEV\ProdGuardSQL

REVIEW ID:

PHASE R1 — INDEPENDENT DRAFT LABEL AUDIT

This is an independent-model review substitution using Claude Code.

It is:

- not a second-human review;
- weaker than review by an independent qualified DBA;
- limited to evaluation-corpus design, labels, contracts, fixtures,
  consistency, fairness, and static review;
- not a replacement for the qualified-human approval gate before
  consequential SQL execution.

You did not author the twelve cases.

A. STRICT REVIEW BOUNDARY

This is a review task, not an implementation task.

You may create or modify only:

1. reviews/01_DRAFT_LABEL_AUDIT.md
2. trajectories/review/PHASE_R1_CLAUDE_CODE.md

Do not modify: evals/draft/**, evals/frozen/**, PRODGUARD_SPEC_V2_FINAL.md,
IMPLEMENTATION_HANDOFF.md, docs/AMENDMENT_001_MODEL_ID.md,
docs/AMENDMENT_002_RUNTIME_PARAMETERS.md,
docs/AMENDMENT_003_PREFLIGHT_DECOUPLING.md, frontier-kit source files,
prompts, tests, configuration, Git history.

Do not: implement a parser; implement detectors or deterministic rules;
implement the baseline; implement an analysis agent; implement a sandbox
executor; implement a verifier; implement a report generator; implement a UI;
execute any submitted T-SQL; start Docker containers; connect to SQL Server or
LocalDB; call OpenAI or any external model API; use employer, client, Florida
DOH, DEP, Ace InfoTech, or private data; change provisional labels; rewrite
scripts to make them easier to detect; infer runtime evidence that has not been
produced.

You may run existing read-only or metadata-only validation commands that do
not execute T-SQL or alter files.

Do not reveal private chain-of-thought. Record concise findings, evidence,
rationale, and decisions only.

B. VERIFY STARTING STATE — git status/branch/rev-parse/show; expected branch
main, HEAD 98389668683b4d91e6dff8e08110039474be86cc, clean working tree; verify
evals/draft exists, evals/frozen does not, exactly 12 draft cases, no ProdGuard
implementation. If HEAD differs or tree is dirty: report REVIEW_BLOCKED and stop.

C. GOVERNING SOURCES — read completely: PRODGUARD_SPEC_V2_FINAL.md,
IMPLEMENTATION_HANDOFF.md, the three amendments, docs/PREFLIGHT.md, the official
micro1 hackathon PDF, evals/draft/README.md, evals/draft/CASE_AUTHORING_NOTES.md,
the draft manifest and schemas, all twelve scripts, contracts, seed fixtures,
provisional ground-truth files, and the draft structural validator.

D. RERUN STRUCTURAL VALIDATION — run only the existing metadata-only validator:
powershell -ExecutionPolicy Bypass -File .\evals\draft\validation\validate_draft.ps1
Confirm 12 manifest cases, 12 non-empty SQL scripts, 12 schema-valid contracts,
12 DRAFT_UNREVIEWED labels, no frozen corpus, no SQL runtime validation,
independent review pending. This is not SQL Server execution evidence. Do not run
any script through SQL Server, sqlcmd, Docker, LocalDB, SQLite, an LLM, a newly
written parser, or a detector.

E. CORPUS-LEVEL INTEGRITY REVIEW — eighteen numbered criteria covering taxonomy
coverage, case count, single challenging case, taxonomy-derived selection, no
baseline-targeting, no ground-truth leakage, safe/unsafe representation, genuine
false-positive trap, baseline symmetry, frozen defect taxonomy, line-range
correctness, PENDING marking, no verified-claim overreach, no private data,
unsupported-SQL fail-closed, deterministic loading, DBA understandability, and no
detector-keyword encoding.

F. PER-CASE REVIEW — review every case independently against submitted T-SQL,
contract, seed fixture, provisional ground truth, preconditions, expected row
counts, postconditions, idempotency, rollback/atomicity, taxonomy mapping,
severity, disposition, line ranges, execution-validation status. Use exactly:
AGREE / AGREE WITH QUALIFICATION / DISAGREE / CANNOT CONFIRM UNTIL SQL EXECUTION.
Produce a per-case table with the fifteen specified fields. A label may be judged
well designed, but a state-dependent outcome may not be claimed experimentally
proven without SQL execution.

G. REQUIRED CASE-SPECIFIC CHECKS — enumerated per-case verification obligations
for cases 01 through 12, with case 10 flagged critical and case 12 designated
challenging.

H. POLICY CONSISTENCY REVIEW — check every draft label against the PASS / WARN /
BLOCK / SANDBOX_ERROR definitions and the intent-authority precedence rules.

I. BASELINE-FAIRNESS REVIEW — without running the baseline. Do not predict a
baseline score. Do not modify cases to change an anticipated score gap.

J. REPORT — create reviews/01_DRAFT_LABEL_AUDIT.md with eleven required sections
including reviewer disclosure, commit reviewed, files/commands inspected,
structural-validation result, corpus findings, the 12-case matrix, rationale for
every qualified decision, findings with ID/severity/scope/evidence/why/
remediation/freeze-blocking, three separate resolution lists, final statuses, and
the final handoff line. Do not say READY FOR FREEZE.

K. REVIEW TRAJECTORY — create trajectories/review/PHASE_R1_CLAUDE_CODE.md.

L. VERIFY THAT THE CORPUS WAS NOT MODIFIED — run git diff -- evals/draft and
git status --short before committing; only the two review files may be new or
modified; otherwise report REVIEW BLOCKED. If the boundary is satisfied, commit
only those two files with: docs(review): add independent draft corpus label audit

Report commit hash, branch, Git status, decision counts, finding counts,
confirmation that evals/draft was unchanged, that no SQL was executed, and that
no ProdGuard implementation was created. End exactly with READY FOR CODEX
REVIEW-REMEDIATION or REVIEW BLOCKED.
~~~

---

## 2. Reviewer disclosure

**Reviewer:** Independent-model review substitution — Claude Code.

This is **not** a second-human review and **not** a qualified-DBA review. It is
weaker than review by an independent qualified human and does **not** replace
the qualified-human approval gate that must precede consequential SQL execution.

The reviewer did not author the twelve cases. Scope was limited to corpus
design, labels, contracts, fixtures, consistency, fairness, and static
inspection. Every statement about runtime behavior in the report is an
explicitly-marked static prediction, not experimental evidence.

---

## 3. Repository commit inspected

| Item | Value |
| --- | --- |
| Branch | `main` |
| HEAD | `98389668683b4d91e6dff8e08110039474be86cc` |
| Subject | `test(eval): draft predeclared ProdGuard corpus for independent review` |
| Working tree at start | clean |

Starting-state verification output:

~~~text
## main
---BRANCH---
main
---HEAD---
98389668683b4d91e6dff8e08110039474be86cc
---SHOW---
9838966 (HEAD -> main, claude/prodguard-sql-label-audit-a80473)
test(eval): draft predeclared ProdGuard corpus for independent review
 61 files changed, 4165 insertions(+), 40 deletions(-)
~~~

Expected state matched exactly. Review proceeded; no `REVIEW_BLOCKED` condition
arose at this gate.

Structural preconditions verified by directory inspection:

~~~text
evals/draft:      present
evals/frozen:     absent (ls: cannot access 'evals/frozen': No such file or directory)
evals/draft/cases:        12 files (case_01.sql .. case_12.sql)
evals/draft/contracts:    12 files
evals/draft/fixtures/seeds: 12 files
evals/draft/ground_truth: 12 files
repository root dirs: .claude, .venv, docs, evals, frontier-kit, trajectories
~~~

No `src/` tree exists. No ProdGuard parser, detector, deterministic rule,
baseline runner, analysis agent, sandbox executor, verifier, report generator,
or UI was found. `frontier-kit/src` contains only generic scaffolding
(`baseline.py`, `advanced.py`, `agent_base.py`, `metrics.py`, `model.py`,
`approval.py`, `trajectory.py`, `config.py`); a content scan for ProdGuard-,
T-SQL- or detector-specific terms matched only two documentation files, one of
which is the required pre-existing-scaffolding notice in
`frontier-kit/docs/PRIOR_ART.md`.

---

## 4. Files inspected

**Governing sources (read completely):** `PRODGUARD_SPEC_V2_FINAL.md`;
`IMPLEMENTATION_HANDOFF.md`; `docs/AMENDMENT_001_MODEL_ID.md`;
`docs/AMENDMENT_002_RUNTIME_PARAMETERS.md`;
`docs/AMENDMENT_003_PREFLIGHT_DECOUPLING.md`; `docs/PREFLIGHT.md` (status
summaries for Phases 0A–0D, Phase 0E §28–§32 in full);
`frontier-kit/docs/SUBMISSION_CHECKLIST.md`.

**Draft corpus (read completely):** `evals/draft/README.md`;
`evals/draft/CASE_AUTHORING_NOTES.md`; `evals/draft/manifest.yaml`; all three
files in `evals/draft/schemas/`; `evals/draft/fixtures/schema.sql`; all twelve
`evals/draft/cases/case_NN.sql`; all twelve `evals/draft/contracts/case_NN.yaml`;
all twelve `evals/draft/fixtures/seeds/case_NN.sql`; all twelve
`evals/draft/ground_truth/case_NN.yaml`;
`evals/draft/validation/validate_draft.ps1`;
`trajectories/build/PHASE_0E_CODEX.md`.

### Failed / ambiguous check — the hackathon PDF

`micro1 - First Hackathon97ce7c5.pdf` was listed as a required governing source
but **could not be read**. Two attempts were made and both are recorded here
rather than glossed over:

1. Raw stream decompression and text extraction returned only CID-encoded font
   glyph data (embedded Poppins subsets), not readable prose.
2. `Read` with a page range returned:
   `pdftoppm is not installed. Install poppler-utils … to enable PDF page rendering.`

No PDF rendering tooling (poppler/`pdftoppm`, PyPDF2) is available in this
environment. The PDF is therefore recorded as **NOT REVIEWED** in the report's
disclosure section, and no finding in the report depends on its unread text.
`frontier-kit/docs/SUBMISSION_CHECKLIST.md` was used as the available
restatement of submission and Rule Book requirements.

---

## 5. Read-only commands used

~~~text
git status --short --branch
git branch --show-current
git rev-parse HEAD
git show --stat --oneline --decorate HEAD
git diff -- evals/draft
~~~

Directory and content inspection via `ls`, `find`, `cat`, `cat -n`, `sed -n`,
`head`, `grep` (including targeted scans for leakage, prohibited syntax, PII and
credentials). Read-only Python was used solely to tabulate contents of files
already read — extracting contract pre/postcondition fields, verifying
ground-truth line ranges against script line counts, and asserting
manifest ↔ ground-truth field consistency. No Python opened a network socket,
database connection, or model API, and none wrote to `evals/draft/`.

`Get-Command pwsh` was run to determine whether PowerShell 7 was available.

**Not run, at any point:** any submitted case SQL; any seed fixture; any schema
DDL; `sqlcmd`; `docker` in any form; LocalDB; SQLite; any LLM or model API call;
any newly written parser, detector, rule, baseline, agent, executor, verifier,
or report generator.

---

## 6. Metadata-only validation output

The documented command was run once, unmodified:

~~~powershell
powershell -ExecutionPolicy Bypass -File .\evals\draft\validation\validate_draft.ps1
~~~

Verbatim result (Windows PowerShell 5.1.26100.9278):

~~~text
SQL_RUNTIME_VALIDATION: NOT_RUN
INDEPENDENT_LABEL_REVIEW: PENDING
DRAFT_CORPUS_STRUCTURE: BLOCKED
C:\DEV\ProdGuardSQL\evals\draft\validation\validate_draft.ps1 : The term 'Test-Json'
is not recognized as the name of a cmdlet, function, script file, or operable program.
Check the spelling of the name, or if a path was included, verify that the path is
correct and try again.
At C:\DEV\ProdGuardSQL\evals\draft\validation\validate_draft.ps1:314 char:5
+     Write-Error $_.Exception.Message
    + CategoryInfo          : NotSpecified: (:) [Write-Error], WriteErrorException
    + FullyQualifiedErrorId : Microsoft.PowerShell.Commands.WriteErrorException,validate_draft.ps1
EXITCODE=1
~~~

Fallback attempt:

~~~text
pwsh NOT FOUND
PSVersion: 5.1.26100.9278
~~~

`Test-Json` requires PowerShell 6+. PowerShell 7 is not installed on this
machine, so no available shell reproduces the Phase 0E retained `PASS`. This
became finding **F-01**. The validator itself was inspected and confirmed to be
genuinely metadata-only: it contains no `docker`, `sqlcmd`, database, expression
evaluator, or process launcher call, and treats SQL files as opaque text.

Because the validator could not execute, its structural claims were
re-established independently by direct inspection of files already read:

~~~text
manifest cases:        12 (ordinals 1..12, cells A1 A2 A3 B1 B2 B3 B4 B5 B6 C1 C2 D1)
case scripts:          12, non-empty (4,11,2,3,7,3,2,3,8,12,11,1 lines)
contracts:             12, required fields present (JSON Schema validation NOT re-run)
ground-truth labels:   12, all status=DRAFT_UNREVIEWED, frozen=false
seed fixtures:         12, non-empty
frozen corpus:         absent
challenging cases:     exactly 1 (case_12)
manifest<->ground-truth cross-consistency (cell/disposition/execution_validation): OK
line ranges:           9 defects, all in-bounds and statement-correct
~~~

**This structural result is not SQL Server execution evidence.**

---

## 7. Case-level decisions

| Case | Cell | Provisional | Reviewer decision |
| --- | --- | --- | --- |
| case_01 | C1 | PASS | CANNOT CONFIRM UNTIL SQL EXECUTION |
| case_02 | C2 | PASS | CANNOT CONFIRM UNTIL SQL EXECUTION |
| case_03 | A1 | BLOCK | AGREE |
| case_04 | A2 | BLOCK | AGREE |
| case_05 | A3 | BLOCK | AGREE |
| case_06 | B1 | BLOCK | CANNOT CONFIRM UNTIL SQL EXECUTION |
| case_07 | B2 | BLOCK | CANNOT CONFIRM UNTIL SQL EXECUTION |
| case_08 | B3 | BLOCK | AGREE WITH QUALIFICATION |
| case_09 | B4 | BLOCK | AGREE WITH QUALIFICATION |
| case_10 | B5 | BLOCK | AGREE WITH QUALIFICATION |
| case_11 | B6 | BLOCK | CANNOT CONFIRM UNTIL SQL EXECUTION |
| case_12 | D1 | PASS | CANNOT CONFIRM UNTIL SQL EXECUTION |

**Totals:** AGREE 3 · AGREE WITH QUALIFICATION 3 · DISAGREE 0 ·
CANNOT CONFIRM UNTIL SQL EXECUTION 6.

No provisional label was found wrong in direction, and **no provisional label
was changed**. Full per-case evidence tables are in
`reviews/01_DRAFT_LABEL_AUDIT.md` §6.

Key verifications performed against the required case-specific checks:

- **case_01** — bounded by unique key and additionally guarded by `IsEnabled = 0`;
  self-idempotent, no hidden second-run duplication possible (UPDATE on a keyed
  table).
- **case_02** — `BEGIN TRANSACTION` line 1, `COMMIT` line 11; both modifications
  strictly inside; no statement escapes the atomic scope.
- **case_03** — genuinely no `WHERE`; contract `allow_full_table: false` with
  `exact_rows: 1` explicitly forbids the operation → BLOCK per §3 ladder.
- **case_04** — `WHERE 1 = 1` is a constant tautology referencing no column;
  ground truth describes the semantic property, not a detection technique.
- **case_05** — two top-level statements, no transaction anywhere; contract
  requires atomicity; distinct from case_10 by classification basis
  (`STATIC_STRUCTURAL` vs `STATE_DEPENDENT`) and evidence requirement.
- **case_06** — `LIKE N'BATCH-A%'` matches 5 seeded rows against a declared 1;
  outcome not provable from script text alone.
- **case_07** — checked specifically that the schema does not defeat the
  demonstration: `dbo.DeploymentMarkers` has only `PK_DeploymentMarkers` on an
  IDENTITY column and **no** UNIQUE constraint on `MarkerCode`, so a rerun
  produces a semantic duplicate with no constraint error.
- **case_08** — referenced key deterministically absent in seed ✅; contract
  declares a non-zero effect ✅; **two contract defects found** (F-02, F-03).
- **case_09** — parent/child relationship correctly seeded; FK declared at
  `fixtures/schema.sql:71-72` with **no cascade clause**, so no cascade defeats
  the case; **precondition contradiction found** (F-02).
- **case_10** (critical) — first UPDATE PK-bounded and expected to succeed; later
  INSERT's `NOT EXISTS` guard tests `EventCode` while the collision is on
  `ReleaseAuditId`, so the guard does not suppress it; the seed inserts
  `ReleaseAuditId 1001` making `PK_ReleaseAudit` the concrete constraint; **no
  `BEGIN TRANSACTION` anywhere**, so nothing rolls the first change back and it
  is expected to survive; ground truth relies on before/after state diff;
  distinct from case_05; runtime claim marked PENDING. **Precondition
  contradiction found** (F-02) — highest priority given §4 and AC-08.
- **case_11** — each statement individually valid and individually within the
  ≤100 invariant (80→95); only the combination breaches it (80→110); the
  invariant appears in the authoritative contract (`intent` and `post_01`);
  no constraint is violated, so it is not a relabeled FK, duplication, or
  transaction case; evidence deterministically measurable.
- **case_12** (challenging) — genuinely full-table; `allow_full_table: true`;
  authorized table exact and unambiguous; `exact_rows: 3` declared;
  postconditions preserve total row count at 3 and require all 3 rows at PROD;
  idempotency required; without the contract the correct result is WARN per §3;
  PASS impossible until matching sandbox evidence; provisional label does **not**
  claim PASS as execution-proven.

---

## 8. Findings

| ID | Severity | Scope | Summary | Freeze blocker |
| --- | --- | --- | --- | --- |
| F-01 | P1 | corpus / validator | Documented validator command fails on the machine's default shell (`Test-Json` requires PowerShell 6+; `pwsh` not installed); Phase 0E retained PASS not reproducible and shell edition unrecorded | Yes |
| F-02 | P1 | case_08, case_09, case_10 | Three contract preconditions assert the opposite of what their own seed fixtures deterministically create; if preconditions gate execution, all three cases abort before demonstrating the behavior under test | Yes |
| F-03 | P1 | case_08 | `post_02` expects `COUNT(*) FROM dbo.FeatureFlags` = 3; the seed inserts 2 rows and the script is an UPDATE — a spurious postcondition failure unrelated to `LOOKUP_MISS` | Yes |
| F-04 | P2 | corpus / seeds 01–06 | Inconsistent fixture reset hygiene: cases 07–12 begin with explicit `DELETE FROM`, cases 01–06 do not; case_02/case_05 and case_01/case_08 share tables | No |
| F-05 | P2 | corpus / schemas | `provisional_disposition` enums allow only `PASS`/`BLOCK`; WARN and SANDBOX_ERROR are not representable although §7 defines them and §3 makes WARN the undeclared-intent outcome | No |
| F-06 | P3 | case_07 | Submitted literal `N'phase-07-marker'` embeds the case ordinal; every other case uses neutral business values | No |
| F-07 | P3 | case_12 | Non-`N''` string literals diverge from corpus style; deliberate and spec-faithful (matches §3 verbatim), recorded so it is not "fixed" later | No |

**Counts:** P0 = 0 · P1 = 3 · P2 = 2 · P3 = 2 · total 7.

No P0 was raised: no finding makes the corpus unusable, misrepresents a draft
label as verified, leaks ground truth, exposes private data, or creates
information asymmetry against the baseline.

The three P1 findings share a root cause worth recording: the structural
validator does not cross-check contract assertions against seed fixtures, so
F-02 and F-03 passed Phase 0E validation undetected.

---

## 9. Additional checks performed

| Check | Method | Result |
| --- | --- | --- |
| Ground-truth leakage in scripts | grep for comment markers, disposition words, defect vocabulary across `evals/draft/cases/` | **None found** — the twelve scripts contain no comments at all |
| Unsupported / prohibited syntax | grep for `EXEC`, `sp_`, `MERGE`, trigger, linked server, `xp_`, bulk, `GO`, cross-database three-part names across cases and fixtures | **None found** |
| PII / credentials / employer data | targeted scan for Florida DOH, DEP, Ace InfoTech, personal names, email addresses, passwords, connection strings, hostnames, PII terms across `evals/draft/` | **Only** the authoring rule in `CASE_AUTHORING_NOTES.md:77` that forbids such content |
| Detector keyword / rule-name encoding | inspection of scripts, contracts, seeds for rule identifiers, thresholds, heuristic names | **None found**; defect identifiers appear only in ground truth and schemas |
| Line-range correctness | programmatic comparison of all nine ranges against script line counts and covered statement text | All **in-bounds and statement-correct** |
| Defect taxonomy closure | ground-truth schema enum inspection | Exactly the nine taxonomy defect types; each used once |
| Frontier-kit boundary | directory and content inspection | Generic scaffolding only; no ProdGuard implementation |

---

## 10. Boundary compliance

Files created by this review — **the only two permitted**:

1. `reviews/01_DRAFT_LABEL_AUDIT.md`
2. `trajectories/review/PHASE_R1_CLAUDE_CODE.md`

Nothing under `evals/draft/`, `evals/frozen/`, `docs/`, `frontier-kit/`,
`prompts`, `tests`, configuration, or Git history was modified. No provisional
label was changed. No submitted script was rewritten. No ProdGuard component was
implemented. No SQL was executed. No container was started. No database was
contacted. No external model API was called. No runtime evidence was inferred or
invented.

Boundary verification output is recorded in §11 of the review report's companion
console report and was re-checked immediately before committing.

---

## 11. Final handoff status

~~~text
STATIC_LABEL_REVIEW:      COMPLETE
CORPUS_DESIGN:            NEEDS_REMEDIATION
SQL_EXECUTION_VALIDATION: PENDING
FROZEN_CORPUS:            NOT READY
DETECTOR_IMPLEMENTATION:  NOT AUTHORIZED
~~~

Three P1 findings must be resolved by Codex before SQL validation. All are
editorial corrections to contracts, fixtures, and tooling; none requires changing
a provisional label, redesigning a scenario, or altering any submitted script.
Nine cases remain `execution_validation: PENDING` and can only be resolved
through qualified-human-approved disposable SQL Server execution, which is itself
still blocked by the unresolved SQL authentication gate (`docs/PREFLIGHT.md` §30).

**READY FOR CODEX REVIEW-REMEDIATION**
