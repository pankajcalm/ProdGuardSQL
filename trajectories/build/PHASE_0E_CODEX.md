# ProdGuard SQL - Phase 0E Codex trajectory

**Recorded:** 2026-08-30 (America/New_York)
**Workspace:** C:\DEV\ProdGuardSQL
**Starting branch:** main
**Starting commit:** b840984484b2b809d32562031d02ca99088b9ee4

This is a sanitized build record. It contains no API-key value, SQL-password
value, authorization header, private machine path, or production data. The
exact instruction below necessarily preserves the human's non-secret account
configuration attestations and the organization names prohibited from corpus
content; none of those names or any employer/client data appears in the draft
cases, contracts, fixtures, or labels.

## Exact instruction received

~~~text
Continue ProdGuard SQL in:

C:\DEV\ProdGuardSQL

PHASE 0E — TIME-BOXED MODEL VERIFICATION, SQL AUTH DIAGNOSIS,
AND EVALUATION-CORPUS DRAFTING

This phase corrects an overly serialized preflight process.

PROCESS AMENDMENT

1. OpenAI model verification and SQL Server authentication verification are
   independent gates.

2. SQL failure must not suppress or prevent the authorized OpenAI smoke request.

3. A proposed evaluation corpus may now be created under:

   evals/draft/

   before SQL preflight is completely resolved.

4. Draft material may not be called frozen evidence.

5. No baseline runner, parser, detector, deterministic rule, analysis-agent
   implementation, sandbox executor, verifier, report generator, or UI may be
   implemented.

6. No case may move from evals/draft to evals/frozen until:
   - state-dependent behavior is verified against SQL Server;
   - Claude Code completes the independent-model label review;
   - all accepted review findings are resolved;
   - the final frozen commit is created.

7. Time-box infrastructure diagnosis to 45 minutes. Do not consume the remaining
   hackathon period through repeated preflight-only phases.

============================================================
A. OPENAI MODEL VERIFICATION — RUN FIRST
============================================================

The human confirms:

- the API organization now shows a $10.00 prepaid balance;
- auto-reload is disabled;
- a newly created restricted key is installed as OPENAI_API_KEY;
- List Models has Read permission;
- Responses /v1/responses has Write permission;
- all parent terminals and Codex were restarted.

I authorize exactly one no-retry Responses API smoke request.

Verify only that OPENAI_API_KEY is present and non-empty.
Never display, echo, inspect, log, persist, or expose its value.

Make the approved request using:

- model: gpt-5.6-terra
- endpoint: Responses API
- reasoning effort: none
- temperature: omitted
- max output tokens: 100
- tools: none
- store: false
- strict JSON schema
- transport retries: 0
- no private, employer, client, or project-sensitive prompt content

Record:

- HTTP status
- x-request-id
- requested model
- response.model
- SDK version
- input tokens
- output tokens
- reasoning tokens
- prompt hash
- schema hash
- parameter hash
- sanitized failure information, if any

If successful:

- finalize docs/AMENDMENT_001_MODEL_ID.md;
- create docs/AMENDMENT_002_RUNTIME_PARAMETERS.md;
- lock identical model parameters for baseline and ProdGuard:

  model: gpt-5.6-terra
  reasoning_effort: medium
  temperature: omitted
  max_output_tokens: 1200
  transport_retries: 1
  semantic_retries: 0
  evaluation_runs: 3
  maximum_model_calls_per_system_per_case_per_run: 1

If unsuccessful:

- do not retry;
- do not silently substitute a different model;
- preserve the sanitized error;
- continue with SQL diagnosis and corpus drafting;
- keep the model gate marked BLOCKED.

============================================================
B. SQL SERVER DIAGNOSTIC ATTEMPT
============================================================

I authorize one disposable SQL Server container using:

mcr.microsoft.com/mssql/server@sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89

Authorized SQL statements remain exactly:

SELECT 1 AS SmokeResult;
SELECT @@VERSION AS SqlServerVersion;

No native SQL Server or LocalDB instance may be contacted.

Use:

- no persistent volume;
- no production or employer data;
- network mode none;
- no published host port;
- Developer edition;
- immediate cleanup;
- one unique container only.

CREDENTIAL DESIGN

Generate the sandbox password in the controlling child process as:

- literal prefix: Pg!7
- followed by 32 cryptographically random lowercase hexadecimal characters

This guarantees:

- uppercase;
- lowercase;
- numeric;
- symbol;
- shell-safe ASCII;
- adequate length;
- no accidental inclusion of the login name "sa".

Do not output, record, hash, persist, or commit the password.

Pass the same generated value as MSSQL_SA_PASSWORD at container creation.

Acknowledge, rather than classify as a failure, that Docker temporarily stores
the value in disposable container configuration until removal.

Do not inspect or record the Docker Env array.

Before attempting sqlcmd:

1. Wait for SQL Server readiness.
2. Capture and sanitize startup/error-log entries related to:
   - system administrator password setup;
   - login enablement;
   - password-policy evaluation;
   - setup failures;
   - Error 18456.
3. Redact the generated password from all captured material in memory before
   writing any artifact.

Inside the same container, use its own MSSQL_SA_PASSWORD as the sole source of
truth:

  test -n "$MSSQL_SA_PASSWORD" || exit 91
  test "${#MSSQL_SA_PASSWORD}" -eq 36 || exit 92
  export SQLCMDPASSWORD="$MSSQL_SA_PASSWORD"

Then invoke:

  /opt/mssql-tools18/bin/sqlcmd \
    -S tcp:127.0.0.1,1433 \
    -U sa \
    -C -b -l 15 -t 30 -r1 \
    -Q "SELECT 1 AS SmokeResult; SELECT @@VERSION AS SqlServerVersion;"

Record only boolean checks for password presence and expected length.
Never record the password or any derived reversible representation.

If authentication fails:

- capture the corresponding sanitized entries from
  /var/opt/mssql/log/errorlog;
- record the exact Reason text accompanying Error 18456;
- distinguish:
  - login disabled;
  - password mismatch;
  - password evaluation failure;
  - initialization failure;
  - other;
- do not reset the password;
- do not start another container;
- do not guess the cause from State 7 alone.

Always remove the container and verify:

- zero matching containers;
- zero ProdGuard volumes;
- zero ProdGuard networks;
- no temporary host credential variables.

Do not continue repeating SQL smoke attempts after this diagnostic run.

============================================================
C. PREFLIGHT-DECOUPLING AMENDMENT
============================================================

Create:

docs/AMENDMENT_003_PREFLIGHT_DECOUPLING.md

State plainly:

- the earlier process made corpus drafting depend on complete infrastructure
  preflight;
- that dependency was stronger than necessary;
- the integrity-critical requirement is that the corpus be independently
  reviewed, execution-validated, and frozen before detector implementation;
- drafting under evals/draft does not constitute frozen evidence;
- SQL and model preflight must still pass before final evaluation and before
  the frozen corpus is finalized;
- no result may be claimed from unverified draft cases.

This amendment does not weaken:

- sandbox execution;
- human approval;
- freeze-before-detector integrity;
- independent label review;
- clean-environment reproducibility;
- credential protections.

============================================================
D. CREATE THE DRAFT EVALUATION CORPUS
============================================================

Create the proposed corpus under:

evals/draft/

Use the twelve locked taxonomy cells from PRODGUARD_SPEC_V2_FINAL.md.

Create:

- 12 T-SQL scripts;
- 12 deployment contracts;
- synthetic schema definitions;
- deterministic seed fixtures;
- expected preconditions;
- expected postconditions;
- provisional ground-truth labels;
- a machine-readable manifest;
- JSON/YAML validation schemas;
- CASE_AUTHORING_NOTES.md.

Required cases:

01 safe guarded and bounded deployment
02 safe correct explicit transaction
03 unbounded DML without WHERE
04 disguised unbounded DML using WHERE 1=1
05 multi-statement change missing atomicity wrapper
06 row-count blast-radius mismatch
07 non-idempotent insert on second execution
08 hard-coded lookup key matching zero rows
09 referential-integrity failure
10 partial commit surviving a later constraint failure
11 compositional failure
12 authorized full-table operation false-positive trap

Requirements:

- Derive every case from the predeclared taxonomy.
- Do not run any baseline.
- Do not implement any detector.
- Do not tune wording around expected model behavior.
- Do not choose cases based on anticipated baseline weakness.
- Mark every ground-truth file:
  status: DRAFT_UNREVIEWED
- Mark state-dependent labels:
  execution_validation: PENDING
- Case 12 may be PASS only when its contract explicitly authorizes the complete
  table operation and all expected postconditions.
- Case 10 must contain a concrete first modification followed by a constraint
  failure that leaves the first modification committed.
- Use synthetic neutral domains only.
- Include no Florida DOH, DEP, Ace InfoTech, employer, client, or private data.

Validate structure and schemas, but do not claim runtime SQL correctness until
the SQL authentication gate succeeds.

============================================================
E. COMMIT AND HANDOFF
============================================================

Update:

docs/PREFLIGHT.md

Create:

trajectories/build/PHASE_0E_CODEX.md

Commit the draft work with:

test(eval): draft predeclared ProdGuard corpus for independent review

The commit message and documentation must state clearly:

- DRAFT, not frozen;
- no detector exists;
- state-dependent cases await SQL execution verification;
- independent Claude Code review is pending.

Final report must provide separate statuses:

- MODEL_PREFLIGHT: PASS or BLOCKED
- SQL_AUTH_DIAGNOSIS: PASS or BLOCKED
- CORPUS_DRAFT: READY or BLOCKED
- DETECTOR_IMPLEMENTATION: NOT STARTED
- FROZEN_CORPUS: NOT CREATED
- CLAUDE_CODE_REVIEW: PENDING

Report:

- API smoke result;
- returned model and usage, if successful;
- SQL error-log reason;
- SQL cleanup result;
- files created;
- validation results;
- commit hash;
- Git status;
- confirmation that no detector or product implementation exists.

End with one of:

READY FOR CLAUDE CODE DRAFT LABEL REVIEW

or

DRAFT CORPUS BLOCKED
~~~

## Chronology and process amendment

1. The repository began clean on `main` at
   `b840984484b2b809d32562031d02ca99088b9ee4`.
2. The official OpenAI page for `gpt-5.6-terra` was searched and retrieved. It
   confirms the exact model supports the Responses API, structured outputs,
   and reasoning effort `none`.
3. A presence-only check reported `OPENAI_API_KEY` present and non-empty. The
   repository virtual environment reported OpenAI Python SDK 3.6.0.
4. Exactly one no-retry Responses request was made. It succeeded and locked the
   model gate independently of SQL.
5. The final specification, implementation handoff, official ten-page
   hackathon PDF, frontier-kit documentation, and prior preflight evidence were
   reviewed before corpus authoring.
6. The first submitted SQL wrapper was rejected by the JavaScript orchestrator
   during parsing. No shell command, password generation, Docker invocation, or
   container creation occurred.
7. The corrected wrapper made the one authorized container attempt. SQL Server
   became ready, but authentication failed with Error 18456 and the exact
   reason `An error occurred while evaluating the password.` Cleanup passed.
8. Phase 0E explicitly decouples these gates, so SQL failure did not invalidate
   the successful model result or suppress authorized draft authoring.

## Approval and consumption record

- Responses authorization: consumed by exactly one request; no retry,
  model-list request, preliminary authenticated request, or alternate model.
- SQL authorization: consumed by exactly one `docker run`; no second container,
  password reset, native SQL Server contact, or LocalDB contact.
- SQL authorization covered exactly two SELECT statements, sent as one sqlcmd
  batch. No other SQL statement was submitted.
- Draft-corpus authorization: used only under `evals/draft/`.
- No baseline execution or implementation authorization was inferred.
- No Git history rewrite was attempted.

## OpenAI model verification

The key value was not displayed, echoed, logged, persisted, or included in a
request record. The exact non-sensitive request shape was:

~~~python
client = OpenAI(max_retries=0, timeout=60.0)
client.responses.with_raw_response.create(
    model="gpt-5.6-terra",
    reasoning={"effort": "none"},
    max_output_tokens=100,
    tools=[],
    store=False,
    input="Return the required structured status object.",
    text={"format": {
        "type": "json_schema",
        "name": "phase0e_status",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "status": {"type": "string", "enum": ["ok"]}
            },
            "required": ["status"],
            "additionalProperties": False,
        },
    }},
)
~~~

Sanitized result:

~~~text
OPENAI_API_KEY_present=True
OPENAI_API_KEY_non_empty=True
http_status=200
x_request_id=req_79458dbcdbc642f0a3003ed2e0a285e9
requested_model=gpt-5.6-terra
response.model=gpt-5.6-terra
sdk_version=3.6.0
input_tokens=42
output_tokens=15
reasoning_tokens=0
structured_output_valid=True
prompt_sha256=81a5e98cd1a2a3930a543fbb29f44503864be5133430459c8fe92e539192a870
schema_sha256=8e6ecfaa86e29d7c63bb937d3f0f27b8243a39b9ef13fc77181dc937f1693ea8
parameter_sha256=cdc43d04c8755c7935479e6b004026af549f3787707a20d6647d8def7f34bdd9
transport_retries=0
~~~

Hashes are SHA-256 over UTF-8. The prompt preimage is the exact input string
shown above. The schema preimage is canonical JSON with sorted keys and compact
separators. The canonical parameter-record preimage is:

~~~json
{"endpoint":"/v1/responses","file_search":false,"format_name":"phase0e_status","format_type":"json_schema","max_output_tokens":100,"model":"gpt-5.6-terra","prompt_sha256":"81a5e98cd1a2a3930a543fbb29f44503864be5133430459c8fe92e539192a870","reasoning_effort":"none","schema_sha256":"8e6ecfaa86e29d7c63bb937d3f0f27b8243a39b9ef13fc77181dc937f1693ea8","store":false,"strict":true,"temperature":"omitted","tools":[],"transport_retries":0,"web_search":false}
~~~

At the official standard text-token rates retrieved on 2026-08-30, the measured
smoke usage corresponds arithmetically to $0.000264. Provider billing records,
not this arithmetic estimate, are authoritative.

## SQL Server authentication diagnostic

The credential was generated only in the controlling PowerShell child as the
literal prefix `Pg!7` plus 32 cryptographically random lowercase hexadecimal
characters. Its value and any reversible derivative were not output or retained
in a transcript, file, hash, or repository artifact. All Docker CLI processes
other than the authorized `docker run` process inherited no OpenAI, Anthropic,
MSSQL, or sqlcmd credential; only that run process received
MSSQL_SA_PASSWORD, and Docker received the bare environment-variable name.

Sanitized container command shape:

~~~text
docker run --detach
  --name <UNIQUE_PHASE0E_GUID_NAME>
  --pull never
  --restart no
  --network none
  --label com.prodguard.phase=0e
  --env ACCEPT_EULA=Y
  --env MSSQL_PID=Developer
  --env MSSQL_SA_PASSWORD
  mcr.microsoft.com/mssql/server@sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89
~~~

Docker's authorized transient storage of that variable in disposable container
configuration until removal is acknowledged. The Env array was never
inspected. Every inspect operation was field-scoped to one of:

~~~text
{{.HostConfig.NetworkMode}}
{{len .HostConfig.PortBindings}}
{{len .Mounts}}
{{.HostConfig.RestartPolicy.Name}}
{{.State.Running}}
{{.State.ExitCode}}
~~~

Readiness was determined from logs, not by an extra SQL query. Relevant
error-log text was selected with a fixed pattern and redacted in memory before
retention. The exact Bash/sqlcmd shape was:

~~~bash
if test -n "$MSSQL_SA_PASSWORD"; then
  printf "PASSWORD_PRESENT=True\n"
else
  printf "PASSWORD_PRESENT=False\n"
  exit 91
fi
if test "${#MSSQL_SA_PASSWORD}" -eq 36; then
  printf "PASSWORD_LENGTH_36=True\n"
else
  printf "PASSWORD_LENGTH_36=False\n"
  exit 92
fi
export SQLCMDPASSWORD="$MSSQL_SA_PASSWORD"
exec /opt/mssql-tools18/bin/sqlcmd \
  -S tcp:127.0.0.1,1433 \
  -U sa \
  -C -b -l 15 -t 30 -r1 \
  -Q "SELECT 1 AS SmokeResult; SELECT @@VERSION AS SqlServerVersion;"
~~~

Sanitized result:

~~~text
PHASE0E_SQL_DIAGNOSTIC=BLOCKED
STARTED_UTC=2026-08-30T15:53:37.1631313+00:00
FINISHED_UTC=2026-08-30T15:53:57.5213951+00:00
DOCKER_SERVER_VERSION=28.3.2
IMAGE_ID=sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89
CONTAINER_RUN_ATTEMPTED=True
CONTAINER_CREATED=True
NETWORK_MODE=none
PUBLISHED_PORT_BINDING_COUNT=0
MOUNT_COUNT=0
RESTART_POLICY=no
READINESS_REACHED=True
READINESS_POLL=7
READINESS_SECONDS=17.534
READINESS_UTC=2026-08-30T15:53:54.7082212+00:00
SQLCMD_PATH=/opt/mssql-tools18/bin/sqlcmd
PASSWORD_PRESENT=True
PASSWORD_LENGTH_36=True
SQLCMD_EXIT_CODE=1
ERROR_18456_REASON=An error occurred while evaluating the password.
AUTH_FAILURE_CLASSIFICATION=password evaluation failure
CONTAINER_REMOVE_EXIT_CODE=0
CONTAINER_COUNT_AFTER=0
PRODGUARD_VOLUME_COUNT_AFTER=0
PRODGUARD_NETWORK_COUNT_AFTER=0
HOST_MSSQL_SA_PASSWORD_PRESENT_BEFORE=False
HOST_SQLCMDPASSWORD_PRESENT_BEFORE=False
HOST_MSSQL_SA_PASSWORD_PRESENT_AFTER=False
HOST_SQLCMDPASSWORD_PRESENT_AFTER=False
PASSWORD_VALUE_RECORDED=False
PASSWORD_DOCKER_METADATA_VISIBILITY=ACKNOWLEDGED_UNTIL_REMOVAL
DOCKER_ENV_ARRAY_INSPECTED=False
MANAGED_MEMORY_ERASURE_CLAIMED=False
~~~

The relevant pre-request error log said:

~~~text
2026-08-30 15:53:52.70 spid46s     Password policy update was successful.
~~~

The corresponding authentication failure was:

~~~text
2026-08-30 15:53:55.23 Logon       Error: 18456, Severity: 14, State: 7.
2026-08-30 15:53:55.23 Logon       Login failed for user 'sa'. Reason: An error occurred while evaluating the password. [CLIENT: 127.0.0.1]
~~~

Classification uses the exact Reason text, not State 7 alone. The fixed
shell-safe password shape, same-source boolean checks, and successful policy
update remove the earlier transfer/length ambiguity but do not establish why
the SQL Server password evaluator rejected the value. No reset, guess, or
second container followed.

## Amendments

- Amendment 001 was finalized with the successful requested/returned model,
  SDK, request ID, hashes, and provider usage.
- Amendment 002 was created to lock identical baseline and ProdGuard runtime
  parameters and supersede the specification's explicit temperature-zero row.
- Amendment 003 was created to decouple draft authoring from complete
  infrastructure preflight without weakening review, execution, freeze, human
  approval, reproduction, or credential gates.

## Tooling failures and adaptations

1. The first SQL wrapper tool submission failed before execution with
   `SyntaxError: Private field '#MSSQL_SA_PASSWORD' must be declared in an
   enclosing class`. The JavaScript template parser had interpreted a literal
   Bash length expression. No authorization was consumed; the corrected wrapper
   escaped the orchestration boundary.
2. System `pdftotext` was unavailable. The bundled PDF runtime and `pdfplumber`
   were used read-only to inspect the ten-page governing brief.
3. PyYAML was absent from both the repository and bundled Python runtimes.
   Draft `.yaml` files therefore use the JSON-compatible YAML 1.2 subset, which
   permits dependency-free structural validation without weakening the schema.
4. SQL authentication remained blocked with a reproduced, now better-isolated
   password-evaluation failure. The 45-minute diagnostic time box was respected.

## Human checkpoints

- The human authorized the single Responses request and supplied the billing,
  permission, and restart assertions.
- The human authorized one disposable SQL container, the exact two SELECTs,
  immediate cleanup, and the revised credential design.
- The human authorized proposed corpus drafting before complete SQL preflight.
- Claude Code independent-model label review remains pending. It is not a
  second-human review and is weaker than qualified independent-human review.

## Draft corpus authoring

The proposed corpus was created only under `evals/draft/` and follows the
predeclared one-case-per-cell mapping:

| Case | Taxonomy cell | Provisional disposition | Execution state |
| --- | --- | --- | --- |
| 01 | C1 guarded, bounded, contract-satisfying | PASS | confirmation PENDING |
| 02 | C2 correct explicit transaction | PASS | confirmation PENDING |
| 03 | A1 unbounded DML without `WHERE` | BLOCK | NOT_REQUIRED for classification |
| 04 | A2 disguised unbounded DML using `WHERE 1=1` | BLOCK | NOT_REQUIRED for classification |
| 05 | A3 missing atomicity wrapper | BLOCK | NOT_REQUIRED for classification |
| 06 | B1 blast-radius mismatch | BLOCK | PENDING |
| 07 | B2 non-idempotent insert | BLOCK | PENDING |
| 08 | B3 hard-coded lookup miss | BLOCK | PENDING |
| 09 | B4 referential-integrity failure | BLOCK | PENDING |
| 10 | B5 partial commit after later constraint failure | BLOCK | PENDING |
| 11 | B6 compositional failure | BLOCK | PENDING |
| 12 | D1 authorized full-table false-positive trap | PASS | PENDING |

The draft contains:

- 12 submitted T-SQL scripts;
- 12 deployment contracts;
- 12 deterministic seed fixtures;
- 12 provisional ground-truth files;
- one shared neutral synthetic schema;
- one machine-readable manifest;
- three JSON Schemas;
- one non-executing structural validator;
- `README.md` and `CASE_AUTHORING_NOTES.md`.

Every ground-truth file has `status: DRAFT_UNREVIEWED` and `frozen: false`.
Every B1-B6 and D1 state-dependent label has
`execution_validation: PENDING`; C1-C2 execution confirmation is also pending.
All reviewer fields remain `PENDING` / `UNRESOLVED`. No `evals/frozen/`
directory was created.

Three authoring refinements followed static review without executing SQL:

1. Case 11 was reduced from unnecessary `TRY/CATCH` scaffolding to the plain
   supported explicit transaction required for the compositional scenario; its
   provisional evidence line range was updated to lines 3-9.
2. Two unused `CHECK` constraints were removed from the shared schema so the
   fixture remains within the specification's explicitly supported constraint
   types.
3. An unnecessary fixture-only `DBCC CHECKIDENT` was removed from case 07; the
   semantic duplicate scenario does not depend on a particular identity value.

No case wording was derived from baseline behavior. No baseline or detector
was run, and no submitted SQL script or contract assertion was executed.

## Non-executing validation and audit

The structural command was:

~~~powershell
& .\evals\draft\validation\validate_draft.ps1
~~~

It exited 0 with:

~~~text
SQL_RUNTIME_VALIDATION: NOT_RUN
INDEPENDENT_LABEL_REVIEW: PENDING
DRAFT_CORPUS_STRUCTURE: PASS
MANIFEST_CASES: 12
CASE_SCRIPTS: 12 OPAQUE_NONEMPTY_FILES
DEPLOYMENT_CONTRACTS: 12 SCHEMA_VALID
GROUND_TRUTH_LABELS: 12 DRAFT_UNREVIEWED
SEED_FIXTURES: 12 OPAQUE_NONEMPTY_FILES
FROZEN_CORPUS: NOT_CREATED
~~~

The validator checks exact file sets, JSON Schema conformance, locked taxonomy
mappings, draft/review state, artifact paths, uniqueness, contract scoping,
defect line ranges, and selected case 10/case 12 invariants. It treats every
SQL script and seed as opaque nonempty text and never calls Docker, sqlcmd, a
database API, an expression evaluator, or a process launcher.

Additional read-only checks and retained results:

~~~text
git diff --check: exit 0 (line-ending conversion warnings only)
untracked files: 59
evals/draft files: 56
case scripts: 12
contracts: 12
ground-truth files: 12
seed fixtures: 12
evals/frozen exists: False
generated-password-shaped matches: NONE
API-key-shaped matches: NONE
private C:\Users path matches: NONE
unsupported/cross-database SQL construct matches in cases and fixtures: NONE
~~~

Three separate Codex read-only audit passes checked corpus semantics,
documentation and hash reproducibility, and scope/credential hygiene. They are
not the pending Claude Code label review. Accepted findings were resolved before
commit. The final corpus audit found all twelve cases faithful to their locked
taxonomy cells and ready for independent draft-label review, but not runtime
validation or freezing.

## Files created or modified

Phase 0E creates 59 files: 56 under `evals/draft/`,
`docs/AMENDMENT_002_RUNTIME_PARAMETERS.md`,
`docs/AMENDMENT_003_PREFLIGHT_DECOUPLING.md`, and this trajectory. It modifies
`docs/AMENDMENT_001_MODEL_ID.md` and `docs/PREFLIGHT.md`.

Amendment 001 records the verified requested and returned alias while disclosing
that no dated provider snapshot exists. Amendment 002 locks identical runtime
parameters for baseline and ProdGuard. Amendment 003 authorizes only proposed
drafting before the SQL gate is resolved; it does not authorize freezing,
evaluation, or implementation.

## Commit and handoff treatment

The validated work is committed with the exact subject:

~~~text
test(eval): draft predeclared ProdGuard corpus for independent review
~~~

The commit itself cannot contain its own hash without changing that hash. The
resulting hash and post-commit Git status are therefore reported in the external
handoff. The subject and repository tree make clear that this is DRAFT, not
frozen; state-dependent execution validation and independent review remain
pending; no detector or product implementation exists.

## Final Phase 0E statuses

~~~text
MODEL_PREFLIGHT: PASS
SQL_AUTH_DIAGNOSIS: BLOCKED
CORPUS_DRAFT: READY
DETECTOR_IMPLEMENTATION: NOT STARTED
FROZEN_CORPUS: NOT CREATED
CLAUDE_CODE_REVIEW: PENDING
~~~

The SQL blocker is isolated from corpus-review readiness. It must be resolved
under new human authorization before SQL-backed labels, freezing, final
evaluation, or detector implementation.

READY FOR CLAUDE CODE DRAFT LABEL REVIEW
