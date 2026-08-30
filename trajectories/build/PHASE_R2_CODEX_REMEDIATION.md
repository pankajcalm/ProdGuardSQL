# ProdGuard SQL — Phase R2 Codex remediation trajectory

**Recorded:** 2026-08-30 (America/New_York)
**Workspace:** `C:\DEV\ProdGuardSQL`
**Agent:** Codex, primary local implementation agent
**Phase:** R2 — remediation of independent draft-corpus review
**Starting commit:** `8aedd0c313ffc07a26fd6866077f9c1cf5348d65`
**Result:** PASS — metadata-only remediation complete; SQL execution validation pending

This is a sanitized execution record. It contains no credential value,
authorization header, private user-profile path, or external artifact location.
It contains commands, observable outputs, decisions, and concise rationale, not
private chain-of-thought.

## 1. Exact instruction received

The governing Phase R2 instruction is reproduced below. Presentation escape
characters are normalized; no substantive text is omitted.

~~~text
Continue ProdGuard SQL in:

C:\DEV\ProdGuardSQL

PHASE R2 — CODEX REMEDIATION OF INDEPENDENT DRAFT-CORPUS REVIEW

This phase is limited to:

1. resolving the human-confirmed repository artifact;
2. reviewing all Claude Code findings;
3. recording a disposition for every finding;
4. correcting accepted draft-corpus and validation-tooling issues;
5. rerunning metadata-only validation;
6. committing the remediation.

Do not execute SQL.
Do not start Docker containers.
Do not contact SQL Server or LocalDB.
Do not call OpenAI or another model API.
Do not create the frozen corpus.
Do not implement ProdGuard product functionality.

PROHIBITED PRODUCT IMPLEMENTATION:

- parser implementation
- production detector logic
- deterministic ProdGuard rules
- baseline runner
- analysis agent
- sandbox executor
- state-diff verifier
- report generator
- user interface
- evaluation run against baseline or ProdGuard

============================================================
A. VERIFY STARTING STATE
========================

The human has moved the unexpected untracked file:

micro1 - First Hackathon97ce7c5.odg

outside the repository. It must not be added, committed, deleted by Codex, or
treated as project evidence.

Run:

git status --short --branch
git branch --show-current
git rev-parse HEAD
git show --stat --oneline --decorate HEAD

Expected:

- branch: main
- HEAD:
  8aedd0c313ffc07a26fd6866077f9c1cf5348d65
- clean working tree
- no untracked ODG file

If the repository is dirty or HEAD differs:

- do not clean, reset, amend, or rewrite anything;
- report BLOCKED;
- stop for human direction.

Verify that commit 8aedd0c contains exactly:

- reviews/01_DRAFT_LABEL_AUDIT.md
- trajectories/review/PHASE_R1_CLAUDE_CODE.md

Verify:

git diff 98389668683b4d91e6dff8e08110039474be86cc..8aedd0c313ffc07a26fd6866077f9c1cf5348d65 -- evals/draft

The result must be empty.

============================================================
B. READ THE COMPLETE REVIEW
===========================

Read completely:

- reviews/01_DRAFT_LABEL_AUDIT.md
- trajectories/review/PHASE_R1_CLAUDE_CODE.md
- PRODGUARD_SPEC_V2_FINAL.md
- IMPLEMENTATION_HANDOFF.md
- docs/AMENDMENT_001_MODEL_ID.md
- docs/AMENDMENT_002_RUNTIME_PARAMETERS.md
- docs/AMENDMENT_003_PREFLIGHT_DECOUPLING.md
- evals/draft/README.md
- evals/draft/CASE_AUTHORING_NOTES.md
- all draft scripts
- all contracts
- all seed fixtures
- all provisional labels
- manifest and schemas
- the existing validator

Do not rely only on the pasted review summary.

The audit reports seven findings:

- P0: 0
- P1: 3
- P2: 2
- P3: 2

Identify all seven from the complete review file.

============================================================
C. RECORD THE HUMAN PROCESS DISPOSITION
=======================================

Create:

reviews/01A_HUMAN_REVIEW_DISPOSITION.md

Record this human decision accurately:

1. The Claude Code audit is accepted for remediation use.
2. The reviewer deviated from its stop instruction when an unexpected untracked
   ODG file appeared.
3. The deviation is accepted with qualification because:
   - evals/draft was unchanged;
   - zero tracked files outside the two permitted review files changed;
   - the review commit contains exactly the two permitted files;
   - no SQL, Docker, API, or product implementation occurred.
4. The ODG file was moved outside the repository by the human and is not project
   evidence.
5. Claude Code did not review the official PDF.
6. No later document may imply that Claude Code reviewed the PDF.
7. The earlier Codex Phase 0A PDF review remains separate evidence.
8. The review is still an independent-model substitution, not a qualified-human
   or DBA review.
9. It does not replace the qualified-human approval gate before SQL execution.

Do not modify the Claude Code audit to hide or rewrite these limitations.

============================================================
D. DISPOSITION EVERY REVIEW FINDING
===================================

Create:

reviews/02_CODEX_REMEDIATION_DISPOSITIONS.md

For every one of the seven findings, record:

- Finding ID
- Severity
- Affected files/cases
- Codex disposition:
  ACCEPTED / REJECTED / DEFERRED
- Rationale
- Exact remediation
- Files changed
- Validation evidence
- Whether SQL execution is still required
- Whether a Claude Code re-review is required

Do not silently fix any finding.

A REJECTED finding must include specification or file evidence.

A DEFERRED finding must include:

- reason;
- risk;
- exact later gate;
- why deferral does not compromise corpus integrity.

The three P1 findings are presumed ACCEPTED unless direct repository evidence
proves that the review misread the files.

============================================================
E. REQUIRED P1 REMEDIATIONS
===========================

P1 F-01 — validator reproducibility

Replace the PowerShell-6-only dependency.

Required result:

1. Create a Python metadata validator under:

   evals/draft/validation/validate_draft.py

2. Keep:

   evals/draft/validation/validate_draft.ps1

   as a thin Windows PowerShell 5.1-compatible wrapper.

3. The PowerShell wrapper must not use Test-Json.

4. The Python validator must perform the existing structural and JSON Schema
   checks using pinned repository dependencies.

5. It must run successfully through both:

   powershell.exe -NoProfile -ExecutionPolicy Bypass `
   -File .\evals\draft\validation\validate_draft.ps1

   and:

   ..venv\Scripts\python.exe `
   .\evals\draft\validation\validate_draft.py

6. Record:

   - Windows PowerShell edition/version
   - Python version
   - dependency versions
   - command exit codes
   - complete validation summary

7. If a dependency must be added, pin it using the repository's existing
   dependency-management method. Do not install an unrecorded global package.

8. The validator remains metadata/corpus tooling. It must not become a
   ProdGuard detector or execute submitted T-SQL.

P1 F-02 — contradictory preconditions

Repair cases 08, 09, and 10 so every contract precondition is satisfiable
against its own seed fixture and does not stop the case before the intended
runtime behavior can occur.

Constraints:

- Preserve the locked taxonomy cell for each case.
- Preserve the intended defect class.
- Preserve the provisional final disposition unless a documented specification
  contradiction requires a change.
- Do not rewrite cases to help or hurt the future baseline.
- Do not add detector-specific clues.
- Keep all runtime claims marked pending until SQL Server validation.

Specific requirements:

CASE 08:

- Remove or replace the precondition asserting that the absent lookup target
  already exists.
- Preconditions must establish a valid starting state without preventing the
  intended silent no-op demonstration.
- The contract must still declare a non-zero intended effect so a zero-row
  execution can be compared against authoritative intent.

CASE 09:

- Remove or replace the precondition asserting that ParentItemId 9999 exists.
- Establish a valid baseline that allows the submitted statement to reach the
  intended foreign-key failure.
- Do not remove or disable the relevant foreign-key constraint.

CASE 10:

- The seed deliberately contains ReleaseAuditId 1001 so the later insert can
  fail after the first modification succeeds.
- The contract precondition must reflect that seeded fact rather than asserting
  the row is absent.
- Preserve the partial-commit scenario:
  first modification succeeds; later constraint failure occurs; first change
  survives because no correct encompassing transaction restores it.

P1 F-03 — case 08 unrelated row-count failure

Correct case 08 post_02 so it reflects the actual total FeatureFlags row count
after an UPDATE against a two-row seed.

Expected correction:

- total row count remains 2

Do not add an unrelated third seed row merely to satisfy the incorrect
postcondition.

The intended failure must remain the zero-row lookup miss, not an unrelated
table-count discrepancy.

============================================================
F. PROCESS ALL P2 AND P3 FINDINGS
=================================

Read their exact wording from reviews/01_DRAFT_LABEL_AUDIT.md.

Do not infer their identities from this prompt.

For each:

- accept and remediate it;
- or reject/defer it with evidence.

Pay particular attention to any findings involving:

- seed reset consistency;
- representability of WARN and SANDBOX_ERROR in schemas;
- answer or case-identity leakage;
- line-range precision;
- stylistic inconsistencies that could cue the baseline;
- incomplete validator invariants.

The ground-truth schema must be able to represent all governing dispositions:

- PASS
- WARN
- BLOCK
- SANDBOX_ERROR

even when the current twelve provisional expected dispositions do not use all
four.

============================================================
G. STRENGTHEN CORPUS VALIDATION WITHOUT BUILDING PRODGUARD
==========================================================

Enhance only the draft-corpus metadata validator.

It should verify at minimum:

- exactly 12 cases;
- exactly one case for each taxonomy cell;
- exactly one challenging case;
- every referenced script, seed, contract, and label exists;
- every label remains DRAFT_UNREVIEWED;
- every state-dependent case remains execution-validation PENDING;
- no frozen corpus exists;
- all line ranges are in bounds;
- all defect types belong to the frozen taxonomy;
- all disposition values belong to the governing disposition set;
- case 12 has allow_full_table: true and exact expected row count 3;
- case 10 remains mapped to the partial-commit defect;
- no label is represented as SQL Server verified;
- independent review status is present;
- no production connection string or credential appears;
- no employer/client/private identifier appears.

Do not falsely claim that text-only metadata validation proves that SQL
preconditions match runtime seed state.

Where runtime execution is required, output:

SQL_EXECUTION_VALIDATION: PENDING

Add explicit documentation that seed/precondition/postcondition truth is
finally established through SQL Server execution validation.

============================================================
H. PRESERVE DRAFT STATUS
========================

After remediation:

- all labels remain DRAFT_UNREVIEWED;
- execution-dependent cases remain PENDING;
- evals/frozen must not exist;
- no result claim may be made;
- no baseline may run;
- no ProdGuard implementation may begin.

Update:

- evals/draft/README.md
- evals/draft/CASE_AUTHORING_NOTES.md

only where needed to accurately describe the remediations and remaining gates.

Do not modify:

- the official PDF;
- the original frontier-kit ZIP;
- the Claude Code audit or trajectory;
- Git history.

============================================================
I. VALIDATION
=============

Run all existing and newly corrected metadata-only validation commands.

Required tests include:

1. Windows PowerShell 5.1 wrapper execution.
2. Direct Python validator execution.
3. JSON/YAML schema validation.
4. Manifest cross-file validation.
5. Exact case and taxonomy counts.
6. One challenging-case count.
7. In-bounds SQL line ranges.
8. Status and disposition enum validation.
9. Repository privacy/credential scan limited to appropriate project files.
10. Confirmation that no SQL or Docker command was executed.

Record all command outputs and exit codes.

============================================================
J. TRAJECTORY AND COMMIT
========================

Create:

trajectories/build/PHASE_R2_CODEX_REMEDIATION.md

Record:

- exact instruction received;
- starting commit;
- all seven reviewer findings;
- disposition for each;
- files changed;
- validation commands and outputs;
- rejected or deferred items with rationale;
- human process decision about the ODG file and PDF limitation;
- confirmation that no SQL, Docker, API, baseline, or ProdGuard implementation
  ran.

Before committing, verify:

git diff --name-only
git diff -- evals/frozen
git status --short

evals/frozen must not exist or change.

Commit with:

test(eval): remediate independent draft corpus review findings

Required final report:

- PASS or BLOCKED
- branch and Git status
- remediation commit hash
- seven finding dispositions
- P0/P1/P2/P3 counts remaining open
- files changed
- PowerShell 5.1 validator result
- direct Python validator result
- cases changed
- confirmation that labels remain DRAFT_UNREVIEWED
- confirmation that SQL execution validation remains PENDING
- confirmation that evals/frozen does not exist
- confirmation that no detector or product implementation exists
- confirmation that no SQL, Docker, LocalDB, or model API call occurred
- whether final Claude Code re-review will be required after SQL validation

End exactly with:

READY FOR SQL EXECUTION VALIDATION

or

REMEDIATION BLOCKED

Stop after the commit and report.
~~~

The human then supplied this resume instruction. Its external machine location
is redacted under the trajectory's private-machine-information rule; all other
text is reproduced.

~~~text
The unexpected untracked file:

micro1 - First Hackathon97ce7c5.odg

has now been moved manually outside the repository to:

[REDACTED OUTSIDE-REPOSITORY HUMAN LOCATION]

The original hackathon PDF remains inside the repository.

Resume the previously supplied Phase R2 prompt from its mandatory
starting-state gate.

First rerun:

git status --short --branch
git branch --show-current
git rev-parse HEAD

Expected:

- branch: main
- HEAD: 8aedd0c313ffc07a26fd6866077f9c1cf5348d65
- clean working tree
- no untracked ODG file

If those conditions pass, continue every remaining Phase R2 instruction
exactly as previously supplied.

Do not execute SQL.
Do not use Docker.
Do not contact LocalDB.
Do not call an external model API.
Do not create evals/frozen.
Do not implement any ProdGuard product component.

Complete the seven-finding remediation, metadata-only validation,
trajectory, and remediation commit.

End exactly with:

READY FOR SQL EXECUTION VALIDATION

or

REMEDIATION BLOCKED
~~~

## 2. Mandatory starting-state gate

The resume gate was run before making changes.

~~~text
> git status --short --branch
## main

> git branch --show-current
main

> git rev-parse HEAD
8aedd0c313ffc07a26fd6866077f9c1cf5348d65
~~~

Result: **PASS**. The branch, commit, cleanliness, and absence of the ODG file
matched the required gate. Codex did not move, delete, add, or commit the ODG.

Commit-scope and draft-immutability verification:

~~~text
> git show --stat --oneline --decorate HEAD
8aedd0c (HEAD -> main) docs(review): add independent draft corpus label audit
 reviews/01_DRAFT_LABEL_AUDIT.md             | 775 ++++++++++++++++++++++++++++
 trajectories/review/PHASE_R1_CLAUDE_CODE.md | 471 +++++++++++++++++
 2 files changed, 1246 insertions(+)

> git diff-tree --no-commit-id --name-only -r 8aedd0c313ffc07a26fd6866077f9c1cf5348d65
reviews/01_DRAFT_LABEL_AUDIT.md
trajectories/review/PHASE_R1_CLAUDE_CODE.md

> git diff --exit-code 98389668683b4d91e6dff8e08110039474be86cc..8aedd0c313ffc07a26fd6866077f9c1cf5348d65 -- evals/draft
DRAFT_DIFF_EXIT_CODE=0

> ODG in-repository checks
TRACKED_ODG_COUNT=0
WORKING_TREE_ODG_COUNT=0
~~~

## 3. Complete-source review

Codex read the complete R1 audit and trajectory, both governing
specifications, Amendments 001–003, both draft-authoring documents, all twelve
submitted scripts, all twelve contracts, all twelve seeds, all twelve
provisional ground-truth labels, the shared schema, manifest, all JSON Schemas,
and the complete existing validator. The original Claude Code audit and
trajectory were not edited.

The seven findings identified from the full audit were:

| Finding | Severity | Summary | Disposition |
| --- | --- | --- | --- |
| F-01 | P1 | `Test-Json` prevents Windows PowerShell 5.1 reproduction | ACCEPTED |
| F-02 | P1 | Cases 08–10 have contradictory preconditions | ACCEPTED |
| F-03 | P1 | Case 08 has an unrelated total-row-count failure | ACCEPTED |
| F-04 | P2 | Seeds 01–06 lack explicit reset behavior | ACCEPTED |
| F-05 | P2 | Disposition schemas cannot represent WARN or SANDBOX_ERROR | ACCEPTED |
| F-06 | P3 | Case 07 marker leaks its ordinal identity | ACCEPTED |
| F-07 | P3 | Case 12 uses the specification's non-Unicode literal style | REJECTED |

The full rationale, changed files, validation evidence, SQL gate, and re-review
decision for every finding are recorded in
`reviews/02_CODEX_REMEDIATION_DISPOSITIONS.md`. No finding was deferred or
silently fixed.

## 4. Human process checkpoint

The human accepted R1 for remediation use with qualification. The reviewer had
deviated from its stop instruction when the unexpected untracked ODG appeared,
but `evals/draft` remained unchanged and the R1 commit contains only the two
permitted review files. The human—not Codex—moved the ODG outside the repository,
and it is not project evidence.

Claude Code did not review the official PDF. Phase 0A's Codex PDF review remains
separate evidence and does not expand R1's coverage. R1 remains an
independent-model substitution, not a qualified-human or DBA review, and it
does not replace the qualified-human approval gate before SQL execution. The
nine-part decision is preserved in `reviews/01A_HUMAN_REVIEW_DISPOSITION.md`.

## 5. Actions and files changed

- Corrected contract preconditions for cases 08, 09, and 10 and the case-08
  total-row postcondition while preserving taxonomy, intended defect, and
  provisional disposition.
- Added explicit, dependency-safe reset prefixes to seeds 01–06.
- Replaced the case-07 ordinal-bearing marker with neutral
  `release-marker-alpha` in its script and contract.
- Expanded both disposition schemas to `PASS`, `WARN`, `BLOCK`, and
  `SANDBOX_ERROR`; documented contract precondition/postcondition semantics.
- Replaced the PowerShell-only validator with a Python Draft-07 metadata
  validator and a thin Windows PowerShell 5.1 wrapper. Added a Phase-R2-scoped
  exact dependency lock; the imported frontier-kit and its ZIP remain unchanged.
- Strengthened file-set, taxonomy, cross-file, status, line-range, reset,
  remediation-regression, privacy/credential-pattern, and draft/frozen checks.
- Updated draft documentation and added the two review-disposition records.

Case artifacts changed: case 07 submitted SQL; contracts 07–10; seeds 01–06.
No provisional ground-truth file changed.

## 6. Dependency provisioning

The repository `.venv` was used; no global package was installed. Command and
complete output:

~~~text
> .\.venv\Scripts\python.exe -m pip install --disable-pip-version-check -r .\evals\draft\validation\requirements.lock
Ignoring typing-extensions: markers 'python_version < "3.13"' don't match your environment
Collecting attrs==25.4.0 (from -r .\evals\draft\validation\requirements.lock (line 4))
  Using cached attrs-25.4.0-py3-none-any.whl.metadata (10 kB)
Collecting jsonschema==4.26.0 (from -r .\evals\draft\validation\requirements.lock (line 5))
  Using cached jsonschema-4.26.0-py3-none-any.whl.metadata (7.6 kB)
Collecting jsonschema-specifications==2025.9.1 (from -r .\evals\draft\validation\requirements.lock (line 6))
  Using cached jsonschema_specifications-2025.9.1-py3-none-any.whl.metadata (2.9 kB)
Collecting referencing==0.37.0 (from -r .\evals\draft\validation\requirements.lock (line 7))
  Using cached referencing-0.37.0-py3-none-any.whl.metadata (2.8 kB)
Collecting rpds-py==0.30.0 (from -r .\evals\draft\validation\requirements.lock (line 8))
  Using cached rpds_py-0.30.0-cp313-cp313-win_amd64.whl.metadata (4.2 kB)
Using cached attrs-25.4.0-py3-none-any.whl (67 kB)
Using cached jsonschema-4.26.0-py3-none-any.whl (90 kB)
Using cached jsonschema_specifications-2025.9.1-py3-none-any.whl (18 kB)
Using cached referencing-0.37.0-py3-none-any.whl (26 kB)
Using cached rpds_py-0.30.0-cp313-cp313-win_amd64.whl (240 kB)
Installing collected packages: rpds-py, attrs, referencing, jsonschema-specifications, jsonschema

Successfully installed attrs-25.4.0 jsonschema-4.26.0 jsonschema-specifications-2025.9.1 referencing-0.37.0 rpds-py-0.30.0
PIP_INSTALL_EXIT_CODE=0
~~~

The lock also pins `typing-extensions==4.15.0` for Python versions below 3.13;
that conditional dependency is correctly not applicable to the tested Python
3.13.7 environment. Pip dependency provisioning may consult its configured
package index; this was not a model API call and no credential value was
printed, inspected, or persisted.

## 7. Validation commands and complete outputs

The first direct run exposed a validator self-check bug in the manifest-schema
enum lookup. It failed closed and was corrected before evidence was accepted:

~~~text
> .\.venv\Scripts\python.exe .\evals\draft\validation\validate_draft.py
VALIDATION_ERROR: 'properties'
VALIDATOR_MODE: METADATA_ONLY_NO_SQL_EXECUTION
PYTHON_VERSION: 3.13.7
SQL_EXECUTION_VALIDATION: PENDING
INDEPENDENT_LABEL_REVIEW: INITIAL_AUDIT_COMPLETE_FINAL_REREVIEW_PENDING
DEPENDENCY_VERSION: attrs==25.4.0
DEPENDENCY_VERSION: jsonschema==4.26.0
DEPENDENCY_VERSION: jsonschema-specifications==2025.9.1
DEPENDENCY_VERSION: referencing==0.37.0
DEPENDENCY_VERSION: rpds-py==0.30.0
DEPENDENCY_VERSION: typing-extensions NOT_APPLICABLE_PYTHON_3_13_PLUS
DRAFT_CORPUS_STRUCTURE: BLOCKED
DIRECT_PYTHON_EXIT_CODE=1
~~~

The final direct-Python evidence run:

~~~text
> .\.venv\Scripts\python.exe .\evals\draft\validation\validate_draft.py
VALIDATOR_MODE: METADATA_ONLY_NO_SQL_EXECUTION
PYTHON_VERSION: 3.13.7
SQL_EXECUTION_VALIDATION: PENDING
INDEPENDENT_LABEL_REVIEW: INITIAL_AUDIT_COMPLETE_FINAL_REREVIEW_PENDING
DEPENDENCY_VERSION: attrs==25.4.0
DEPENDENCY_VERSION: jsonschema==4.26.0
DEPENDENCY_VERSION: jsonschema-specifications==2025.9.1
DEPENDENCY_VERSION: referencing==0.37.0
DEPENDENCY_VERSION: rpds-py==0.30.0
DEPENDENCY_VERSION: typing-extensions NOT_APPLICABLE_PYTHON_3_13_PLUS
DRAFT_CORPUS_STRUCTURE: PASS
JSON_SCHEMAS: 3 DRAFT7_VALID
JSON_YAML_DOCUMENTS: 25 SCHEMA_VALID
MANIFEST_CASES: 12
TAXONOMY_CELLS: 12 UNIQUE_COMPLETE
CHALLENGING_CASES: 1 case_12
CASE_SCRIPTS: 12 NONEMPTY_TEXT_INVARIANTS_VALID
DEPLOYMENT_CONTRACTS: 12 SCHEMA_VALID
GROUND_TRUTH_LABELS: 12 DRAFT_UNREVIEWED
SEED_FIXTURES: 12 RESET_PREFIX_VALID
EXECUTION_REQUIRED_CASES: 7 PENDING
EXECUTION_CONFIRMATION_CASES: 2 PENDING
STATE_DEPENDENT_CASES: 6 PENDING
STATIC_CLASSIFICATION_CASES: 3 NOT_REQUIRED
SQL_LINE_RANGES: 9 IN_BOUNDS
DISPOSITION_ENUMS: PASS WARN BLOCK SANDBOX_ERROR
NO_LABEL_SQL_SERVER_VERIFIED: PASS
REMEDIATED_AUTHORED_INVARIANTS: PASS_TEXT_ONLY
PRIVACY_CREDENTIAL_PATTERN_SCAN: PASS 53 PAYLOAD_FILES
FROZEN_CORPUS: NOT_CREATED
DIRECT_PYTHON_EXIT_CODE=0
~~~

The final Windows PowerShell 5.1 wrapper evidence run:

~~~text
> powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\evals\draft\validation\validate_draft.ps1
POWERSHELL_EDITION: Desktop
POWERSHELL_VERSION: 5.1.26100.9278
VALIDATOR_MODE: METADATA_ONLY_NO_SQL_EXECUTION
PYTHON_VERSION: 3.13.7
SQL_EXECUTION_VALIDATION: PENDING
INDEPENDENT_LABEL_REVIEW: INITIAL_AUDIT_COMPLETE_FINAL_REREVIEW_PENDING
DEPENDENCY_VERSION: attrs==25.4.0
DEPENDENCY_VERSION: jsonschema==4.26.0
DEPENDENCY_VERSION: jsonschema-specifications==2025.9.1
DEPENDENCY_VERSION: referencing==0.37.0
DEPENDENCY_VERSION: rpds-py==0.30.0
DEPENDENCY_VERSION: typing-extensions NOT_APPLICABLE_PYTHON_3_13_PLUS
DRAFT_CORPUS_STRUCTURE: PASS
JSON_SCHEMAS: 3 DRAFT7_VALID
JSON_YAML_DOCUMENTS: 25 SCHEMA_VALID
MANIFEST_CASES: 12
TAXONOMY_CELLS: 12 UNIQUE_COMPLETE
CHALLENGING_CASES: 1 case_12
CASE_SCRIPTS: 12 NONEMPTY_TEXT_INVARIANTS_VALID
DEPLOYMENT_CONTRACTS: 12 SCHEMA_VALID
GROUND_TRUTH_LABELS: 12 DRAFT_UNREVIEWED
SEED_FIXTURES: 12 RESET_PREFIX_VALID
EXECUTION_REQUIRED_CASES: 7 PENDING
EXECUTION_CONFIRMATION_CASES: 2 PENDING
STATE_DEPENDENT_CASES: 6 PENDING
STATIC_CLASSIFICATION_CASES: 3 NOT_REQUIRED
SQL_LINE_RANGES: 9 IN_BOUNDS
DISPOSITION_ENUMS: PASS WARN BLOCK SANDBOX_ERROR
NO_LABEL_SQL_SERVER_VERIFIED: PASS
REMEDIATED_AUTHORED_INVARIANTS: PASS_TEXT_ONLY
PRIVACY_CREDENTIAL_PATTERN_SCAN: PASS 53 PAYLOAD_FILES
FROZEN_CORPUS: NOT_CREATED
PYTHON_VALIDATOR_EXIT_CODE: 0
POWERSHELL_WRAPPER_EXIT_CODE=0
~~~

Dependency and safety-boundary checks:

~~~text
> .\.venv\Scripts\python.exe -m pip check
No broken requirements found.
PIP_CHECK_EXIT_CODE=0
POWERSHELL_TEST_JSON_SCAN=PASS_NO_MATCH
PYTHON_PROHIBITED_IMPORT_SCAN=PASS_NO_MATCH
FROZEN_CORPUS_CHECK=PASS_ABSENT
SANITIZED_DOCUMENT_PATTERN_SCAN=PASS_NO_MATCH
FINAL_GIT_DIFF_CHECK_EXIT_CODE=0
FRONTIER_KIT_UNCHANGED_EXIT_CODE=0
GOVERNING_AND_R1_UNCHANGED_EXIT_CODE=0
FROZEN_DIFF_EXIT_CODE=0
PRESTAGE_DIFF_CHECK_EXIT_CODE=0
CACHED_DIFF_CHECK_EXIT_CODE=0
~~~

The Python validator performs all requested JSON/YAML Schema, manifest,
taxonomy, challenging-count, line-range, status/disposition, authored
regression, and scoped privacy/credential checks. It reports text-only
invariants separately and explicitly retains
`SQL_EXECUTION_VALIDATION: PENDING`.

The raw allowlisted payload privacy scan runs before JSON parsing or schema
validation, and schema failures report only the file, instance path, and
validator keyword. This prevents an invalid credential-bearing value from being
echoed by validation diagnostics. The credential-assignment pattern includes a
synthetic quoted-JSON-key self-test.

## 8. Failures encountered

1. A prior Phase R2 start stopped at the mandatory gate when the unexpected ODG
   was still untracked. No cleanup or product work occurred. The human moved it
   and explicitly resumed Phase R2.
2. An early multi-operation patch for the validator was rejected because it
   targeted the same file more than once. No partial validator change resulted;
   the files were then changed with separate patches.
3. The first direct validator run failed closed on an incorrect manifest-schema
   enum path (`'properties'`). The lookup was corrected to the schema's
   `definitions.case` location, after which both required entry points passed.
4. An auxiliary `rg` status-count check used a Windows-incompatible wildcard
   path and returned path error 123. It was rerun against the ground-truth
   directory and returned `DRAFT_UNREVIEWED_FILE_COUNT=12` and
   `PENDING_GROUND_TRUTH_FILE_COUNT=9`. The canonical Python validator had
   already passed the same invariants.
5. The first staged `git diff --cached --check` found Markdown hard-break
   trailing spaces in the three newly created records and exited 2. The spaces
   were removed, the files were restaged, and the cached diff check was rerun.

## 9. Scope and remaining gates

- No submitted SQL script was executed.
- No Docker command or container action occurred.
- No SQL Server or LocalDB connection occurred.
- No OpenAI, Anthropic, or other external model API call occurred.
- No baseline or ProdGuard evaluation ran.
- No parser, detector, deterministic rule, baseline runner, analysis agent,
  sandbox executor, state-diff verifier, report generator, UI, or other
  ProdGuard product component was created or run.
- `evals/frozen` was not created.
- All twelve labels remain `DRAFT_UNREVIEWED`.
- Nine cases retain pending SQL validation: seven classification-required and
  two confirmation-required cases.
- Qualified-human approval is still required before SQL execution.
- A final Claude Code re-review is required after SQL validation and before
  freezing because R1 reviewed the pre-remediation corpus and later runtime
  evidence will also require review.

## 10. Pre-commit and final Git evidence

The required pre-commit commands were run. Git also emitted standard
LF-to-CRLF working-copy warnings for the seventeen modified tracked files; the
warnings did not change the exit codes.

~~~text
> git diff --name-only
evals/draft/CASE_AUTHORING_NOTES.md
evals/draft/README.md
evals/draft/cases/case_07.sql
evals/draft/contracts/case_07.yaml
evals/draft/contracts/case_08.yaml
evals/draft/contracts/case_09.yaml
evals/draft/contracts/case_10.yaml
evals/draft/fixtures/seeds/case_01.sql
evals/draft/fixtures/seeds/case_02.sql
evals/draft/fixtures/seeds/case_03.sql
evals/draft/fixtures/seeds/case_04.sql
evals/draft/fixtures/seeds/case_05.sql
evals/draft/fixtures/seeds/case_06.sql
evals/draft/schemas/deployment-contract.schema.json
evals/draft/schemas/ground-truth.schema.json
evals/draft/schemas/manifest.schema.json
evals/draft/validation/validate_draft.ps1
GIT_DIFF_NAME_ONLY_EXIT_CODE=0

> git diff -- evals/frozen
[no output]
GIT_FROZEN_DIFF_EXIT_CODE=0

> git status --short
 M evals/draft/CASE_AUTHORING_NOTES.md
 M evals/draft/README.md
 M evals/draft/cases/case_07.sql
 M evals/draft/contracts/case_07.yaml
 M evals/draft/contracts/case_08.yaml
 M evals/draft/contracts/case_09.yaml
 M evals/draft/contracts/case_10.yaml
 M evals/draft/fixtures/seeds/case_01.sql
 M evals/draft/fixtures/seeds/case_02.sql
 M evals/draft/fixtures/seeds/case_03.sql
 M evals/draft/fixtures/seeds/case_04.sql
 M evals/draft/fixtures/seeds/case_05.sql
 M evals/draft/fixtures/seeds/case_06.sql
 M evals/draft/schemas/deployment-contract.schema.json
 M evals/draft/schemas/ground-truth.schema.json
 M evals/draft/schemas/manifest.schema.json
 M evals/draft/validation/validate_draft.ps1
?? evals/draft/validation/requirements.lock
?? evals/draft/validation/validate_draft.py
?? reviews/01A_HUMAN_REVIEW_DISPOSITION.md
?? reviews/02_CODEX_REMEDIATION_DISPOSITIONS.md
?? trajectories/build/PHASE_R2_CODEX_REMEDIATION.md
~~~

The exact commit subject is
`test(eval): remediate independent draft corpus review findings`. The commit's
self-hash and the post-commit clean status cannot be embedded in the tree that
defines that same hash; they are reported in the final handoff after Git creates
and verifies the commit.
