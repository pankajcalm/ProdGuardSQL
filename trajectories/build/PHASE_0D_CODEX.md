# ProdGuard SQL - Phase 0D Codex trajectory

**Recorded:** 2026-08-29 (America/New_York)
**Workspace:** C:\DEV\ProdGuardSQL
**Result:** **BLOCKED**

This is a sanitized evidence record. It contains no API key, authorization
header, SQL password, organization/project identifier, private host/account
name, or unredacted machine-specific LocalDB label. No product implementation
or evaluation corpus was created.

## Chronology

The human first supplied a short authorization for one minimal no-retry Terra
request. Exactly one request was made with the then-current key; it returned
HTTP 429 insufficient quota. The detailed Phase 0D instruction arrived in the
next turn and separately authorized one disposable SQL container. A later
human message then confirmed another key replacement, explicitly renewed the
one-request authorization, and ordered SQL first and the API request second.

An initial SQL orchestration wrapper terminated before docker-run because of a
nested here-string delimiter collision; read-only checks proved that it created
no container and no host credential variable. The corrected wrapper then made
the single authorized container attempt. SQL Server reached readiness, but the
sole approved sqlcmd batch failed authentication with error 18456, state 7.
Cleanup succeeded. Section C requires stopping on that login failure and
prohibits another container, so the newly authorized API request was not made.
Documentation and commit work continued to preserve the terminal evidence.

## Exact initial instruction received

~~~text
The OpenAI API organization now shows a $10.00 prepaid balance with
auto-reload disabled.

A newly created project-scoped API key from this funded organization has
replaced the previous OPENAI\_API\_KEY value in the Windows user environment.
Codex has been fully restarted so it can receive the new value.

I approve exactly one no-retry, minimal OpenAI Responses API smoke request
using gpt-5.6-terra under the Phase 0D constraints.

Never print, echo, log, persist, inspect, or reveal the key value.
Continue Phase 0D.
~~~

## Exact detailed instruction received

~~~text
Continue ProdGuard SQL in:

C:\DEV\ProdGuardSQL

PHASE 0D — FINAL SQL AND MODEL PREFLIGHT RECOVERY

The OpenAI API billing balance has now been restored and checked in the same
organization/project used by OPENAI_API_KEY.

This phase must resolve only:

1. SQL Server authentication proof
2. Runtime model verification
3. Runtime-parameter amendments
4. Preflight documentation and commit

Do not create:

- evaluation cases
- contracts
- fixtures
- labels
- parser implementation
- detectors
- deterministic rules
- baseline runner
- analysis-agent implementation
- sandbox executor
- verifier
- report generator
- UI

Do not rewrite Git history again.

============================================================
A. AUTHORIZATIONS
============================================================

I approve:

1. One new disposable SQL Server container from the already pinned image:

mcr.microsoft.com/mssql/server@sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89

2. Execution of exactly:

SELECT 1 AS SmokeResult;
SELECT @@VERSION AS SqlServerVersion;

3. Immediate removal of the container.

4. One no-retry OpenAI Responses API smoke request using:

gpt-5.6-terra

No native SQL Server or LocalDB instance may be contacted.

============================================================
B. SQL PASSWORD DESIGN — ONE SOURCE OF TRUTH
============================================================

The Phase 0C transport path succeeded and SQL Server returned an authentication
rejection. Treat the remaining SQL issue as authentication/credential transfer,
not a Docker-network failure.

Generate one cryptographically random ASCII-only password with:

- at least 24 characters
- uppercase letters
- lowercase letters
- digits
- safe punctuation selected from ! @ # % _ -

Avoid quotes, backticks, dollar signs, ampersands, semicolons, whitespace,
Unicode and control characters.

Never print, log, hash into an artifact, commit or persist the password.

Do not set MSSQL_SA_PASSWORD or SQLCMDPASSWORD in the parent Codex/PowerShell
process environment.

Use a child process with System.Diagnostics.ProcessStartInfo:

- UseShellExecute = false
- add MSSQL_SA_PASSWORD only to the docker-run child-process environment
- invoke docker with the bare option:
  --env MSSQL_SA_PASSWORD
- also supply ACCEPT_EULA=Y and MSSQL_PID=Developer
- no host port
- no volume
- network none
- restart no
- pinned image digest

The parent process must retain the password only in a local in-memory variable
for the duration of container creation.

After SQL Server reaches readiness, do not transfer the password from the host
again.

Execute sqlcmd inside the container using the container's own startup variable:

/bin/bash -lc '
  test -n "$MSSQL_SA_PASSWORD" || exit 91
  export SQLCMDPASSWORD="$MSSQL_SA_PASSWORD"
  exec /opt/mssql-tools18/bin/sqlcmd \
    -S tcp:127.0.0.1,1433 \
    -U sa \
    -C -b -l 15 -t 30 -r1 \
    -Q "SELECT 1 AS SmokeResult; SELECT @@VERSION AS SqlServerVersion;"
'

The retained command record may contain the variable names but never their
values.

This removes the Phase 0C ambiguity in which host-side MSSQL_SA_PASSWORD and
host-side SQLCMDPASSWORD may not have been equivalent.

============================================================
C. SQL PASS CRITERIA
============================================================

Record:

- Docker daemon state
- pinned image verification
- container network mode
- published ports
- attached volumes
- SQL readiness time
- sqlcmd path
- sqlcmd exit code
- SmokeResult
- complete runtime @@VERSION
- edition
- confirmation that the password value was never output
- confirmation that no host-side SQLCMDPASSWORD was created

SQL passes only if:

- sqlcmd exit code is zero
- SmokeResult equals 1
- @@VERSION is returned
- the disposable container is removed
- a fresh process confirms no temporary host credential-variable names exist

In a finally block:

- dispose/overwrite the local password variable where practical
- terminate the child process if still running
- remove the container
- verify zero matching containers
- verify zero ProdGuard volumes
- verify zero ProdGuard networks

Do not require the already-exiting child process to prove that PowerShell's
environment provider has refreshed after removal. The authoritative host
cleanup evidence is:

- the secret was never added to the parent environment
- child process exited
- a fresh process reports no temporary credential variables
- the disposable container was removed

If login still fails:

- capture SQL Server error-log lines relevant to authentication, sanitized
  against secret values
- remove the container
- stop as BLOCKED
- do not start another container

============================================================
D. OPENAI MODEL VERIFICATION
============================================================

Before making the request:

- confirm OPENAI_API_KEY is present without displaying it
- confirm the human statement that API credits were restored
- use the current repository virtual environment and OpenAI SDK 3.6.0
- do not list models or make any preliminary authenticated request

Make exactly one Responses API request:

model: gpt-5.6-terra
reasoning effort: none
temperature: omitted
max_output_tokens: 100
tools: none
store: false
transport retries: 0
strict structured JSON output
private/project content: none

Record:

- HTTP status
- x-request-id
- requested model ID
- response.model
- SDK version
- input tokens
- output tokens
- reasoning tokens
- safely available rate-limit metadata
- prompt hash
- schema hash
- parameter hash

If the request returns another billing error:

- do not retry
- report whether the key appears tied to a different organization or project
- leave the model unlocked
- stop as BLOCKED

If the request returns model-not-found or permission denied:

- do not substitute another model
- stop for human selection

On success, lock identical baseline and ProdGuard model parameters:

model: gpt-5.6-terra
reasoning_effort: medium
temperature: omitted
max_output_tokens: 1200
transport_retries: 1
semantic_retries: 0
evaluation_runs: 3
maximum_model_calls_per_system_per_case: 1

============================================================
E. AMENDMENTS
============================================================

On successful model verification:

1. Finalize docs/AMENDMENT_001_MODEL_ID.md with:

- requested model
- returned response.model
- SDK version
- successful request ID
- prompt/schema/parameter hashes
- retrieval date
- Git commit that will contain the frozen configuration

2. Create docs/AMENDMENT_002_RUNTIME_PARAMETERS.md.

It must explicitly supersede the governing specification's temperature: 0 row
with:

- temperature omitted
- reasoning effort medium
- max output tokens 1200
- one transport retry
- zero semantic retries
- N = 3
- one model call per system per case per run
- identical model parameters for baseline and ProdGuard

Explain that changing any parameter requires a new amendment and a complete
fresh evaluation.

Retain the 72-call planning basis:

12 cases x 2 systems x 3 runs = 72

State that measured usage and actual cost override the estimate.

============================================================
F. EVIDENCE AND COMMIT
============================================================

Update:

docs/PREFLIGHT.md

Create:

trajectories/build/PHASE_0D_CODEX.md

The trajectory must contain:

- exact instructions
- SQL credential-transfer correction
- sanitized command shapes
- SQL results
- model results
- approvals
- failures
- human checkpoints
- amendment decisions
- confirmation that no corpus or product implementation was created

Commit with:

chore: complete SQL and model runtime preflight

Required report:

- PASS or BLOCKED
- current branch and Git status
- Phase 0D commit hash
- SQL image digest
- SQL smoke result
- SQL Server runtime version and edition
- container-cleanup result
- requested and returned OpenAI model
- token usage
- finalized model parameters
- current cost estimate
- reviewer status
- confirmation that no detector exists
- confirmation that no ProdGuard evaluation corpus exists

End with exactly one of:

READY FOR EVALUATION CORPUS DRAFTING

or

BLOCKED

Stop after the report.
~~~

## Exact final authorization received

~~~text
The OpenAI API setup has now been corrected.

Confirmed by the human:

- API prepaid balance: $10.00
- Auto-reload: OFF
- A new project-scoped restricted API key was created
- List models permission: Read
- Responses /v1/responses permission: Write
- All other permissions: None
- The new key replaced OPENAI\_API\_KEY in the Windows user environment
- Codex and all parent terminals were completely closed and reopened

I authorize exactly one no-retry OpenAI Responses API smoke request under the
previously approved Phase 0D constraints.

Never print, echo, inspect, log, persist, hash, or expose the API-key value.

First verify only that OPENAI\_API\_KEY is present and non-empty without printing
its value.

Then continue Phase 0D:

1. Complete the one approved SQL Server smoke-container attempt using the
   one-source-of-truth credential approach.
2. Make exactly one minimal Responses API request using gpt-5.6-terra.
3. Record the requested model, returned response.model, request ID, SDK version,
   and provider-reported usage.
4. Finalize Amendment 001 and create Amendment 002 only if the API call succeeds.
5. Update the Phase 0D trajectory and preflight evidence.
6. Commit the results.
7. Do not create evaluation cases or any ProdGuard implementation yet.

End with exactly one of:

READY FOR EVALUATION CORPUS DRAFTING

or

BLOCKED
~~~

## Actions taken and commands run

The following records command shapes and non-secret outputs. Dynamic container
identifiers and the password value are intentionally redacted.

~~~powershell
git status --short
git branch --show-current
git rev-parse HEAD
docker version
docker context show
docker image inspect mcr.microsoft.com/mssql/server@sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89
docker ps --all --filter "name=prodguard-sqlserver-smoke-phase0d-" --format "{{.Names}}"
~~~

The repository entered Phase 0D clean on branch `main` at commit
`bd5706aef5ad8745859c0bf01670bea428f0d4f3`. During the final audit, the only
working-tree changes were these two Phase 0D evidence documents. Docker server
28.3.2 responded on context `desktop-linux`; the local image ID matched the
approved digest.

The container was created through `System.Diagnostics.ProcessStartInfo`, not by
embedding a password in a command line. Retained Docker operations were:

~~~text
docker run --detach --name <UNIQUE_PHASE0D_NAME> --pull never --restart no --network none --env ACCEPT_EULA=Y --env MSSQL_PID=Developer --env MSSQL_SA_PASSWORD <PINNED_IMAGE>
docker inspect <UNIQUE_PHASE0D_NAME> <OUTPUT_CAPTURED_IN_MEMORY>
docker logs <UNIQUE_PHASE0D_NAME>
docker exec <UNIQUE_PHASE0D_NAME> /bin/bash -lc <APPROVED_SQLCMD_SHAPE>
docker rm --force <UNIQUE_PHASE0D_NAME>
docker ps --all --filter name=prodguard-sqlserver-smoke-phase0d-
docker volume ls --filter label=com.prodguard.phase=0d
docker network ls --filter label=com.prodguard.phase=0d
~~~

Only selected non-secret inspection results were retained. The exact
Docker-inspect field-scoping was not preserved, so this record cannot prove
that a raw in-memory inspect capture excluded Config.Env; no credential value
reached the retained transcript or artifacts. The precise sanitized results
are recorded below and in `docs/PREFLIGHT.md`. A fresh child process checked
`OPENAI_API_KEY` only for presence and non-empty length; it printed booleans
only. No authenticated API command was run with the current key. The official
Terra model documentation was read to confirm the documented endpoint/features
and price basis; documentation was not treated as runtime proof.

No additional approval prompt was necessary: the human explicitly approved
the one container, exact SQL batch, cleanup, and one new API request. The
container and SQL approvals were consumed. The new API authorization remains
unused due the SQL stop condition. Git history rewrite was never requested or
attempted.

## Approvals and consumption state

- The initial short-turn Responses authorization was consumed by one request
  using the then-current key; it returned HTTP 429.
- The final user message explicitly authorized one new request using the
  corrected key. That authorization remains unused because the required
  SQL-first step reached Section C's terminal login-failure branch.
- The one-container SQL authorization was consumed by exactly one container.
- Exactly the two approved SELECT statements were submitted as one sqlcmd batch.
- No retry, second container, alternate model, model-list request, or
  preliminary authenticated request was made.
- No Git history rewrite was attempted.

## OpenAI request shape and result

The earlier request made before the final key replacement used this effective
shape, with no credential value:

~~~python
client = OpenAI(max_retries=0)
client.responses.with_raw_response.create(
    model="gpt-5.6-terra",
    reasoning={"effort": "none"},
    max_output_tokens=100,
    tools=[],
    store=False,
    input="Return the required structured status object.",
    text={"format": {
        "type": "json_schema",
        "name": "phase0d_status",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {"status": {"type": "string", "enum": ["ok"]}},
            "required": ["status"],
            "additionalProperties": False,
        },
    }},
)
~~~

Sanitized earlier-key result:

~~~text
timestamp_utc=2026-08-29T23:10:06.409364+00:00
http_status=429
x_request_id=req_291da6bc961048f588bb6d52f2378497
sdk_exception_type=RateLimitError
provider_error_type=insufficient_quota
provider_error_code=credit_balance_exhausted
requested_model=gpt-5.6-terra
returned_model=unavailable
sdk_version=3.6.0
input_tokens=unavailable
output_tokens=unavailable
reasoning_tokens=unavailable
safe_rate_limit_metadata=unavailable
prompt_sha256=81a5e98cd1a2a3930a543fbb29f44503864be5133430459c8fe92e539192a870
schema_sha256=8e6ecfaa86e29d7c63bb937d3f0f27b8243a39b9ef13fc77181dc937f1693ea8
parameter_sha256=bff9a75abeb8b64c0f529b27e69f529d695023e0190f156e2520292abf867634
~~~

The hashes use SHA-256 over UTF-8. Schema and parameter-record JSON used keys
sorted lexicographically at every level and separators "," and ":" with no
added whitespace. The exact canonical parameter-record preimage was:

~~~json
{"file_search":false,"format_name":"phase0d_status","format_type":"json_schema","max_output_tokens":100,"model":"gpt-5.6-terra","prompt_sha256":"81a5e98cd1a2a3930a543fbb29f44503864be5133430459c8fe92e539192a870","reasoning_effort":"none","schema_sha256":"8e6ecfaa86e29d7c63bb937d3f0f27b8243a39b9ef13fc77181dc937f1693ea8","store":false,"strict":true,"temperature":"omitted","tools":[],"transport_retries":0,"web_search":false}
~~~

The final user message attested that the newly installed project-scoped key
belongs to the funded context. A fresh process checked only presence and
non-emptiness without inspecting or emitting the value. The SQL failure then
stopped the phase before the newly authorized request:

~~~text
OPENAI_API_KEY_present=True
OPENAI_API_KEY_non_empty=True
CURRENT_KEY_AUTHENTICATED_REQUESTS_BY_PHASE0D=0
NEWLY_AUTHORIZED_REQUEST=NOT_ATTEMPTED
requested_model=gpt-5.6-terra
returned_model=unavailable
sdk_version=3.6.0
x_request_id=unavailable
input_tokens=unavailable
output_tokens=unavailable
reasoning_tokens=unavailable
safe_rate_limit_metadata=unavailable
~~~

The earlier 429 exposed no organization/project identifier and says nothing
about the current key. Current-key provider association and runtime access are
therefore human-attested but runtime-unverified.

## SQL credential-transfer correction and result

The approved correction generated one cryptographically random 32-character
ASCII password using uppercase letters, lowercase letters, digits, and only
the allowed safe punctuation. It existed in a parent local variable long
enough to populate the docker-run child environment. No password value is
present in the retained transcript or artifacts; it was not hashed into an
artifact, written to a repository/file evidence artifact, or committed. The
bare Docker environment transfer necessarily made
the value transiently inspectable in child/container configuration until
container removal; this is not represented as zero transient Docker metadata.
Under a strict reading of "never persist," that constraint was not met and
cannot be reconciled with the simultaneously mandated Docker environment
mechanism.
Neither MSSQL_SA_PASSWORD nor SQLCMDPASSWORD was added to the parent process
environment.

An initial orchestration wrapper terminated before `docker run` because its
nested here-string delimiter collided. It returned exit code 0 and no output.
Immediate read-only checks reported zero matching containers and both host
credential-variable names absent. This wrapper failure did not consume the
container authorization. The corrected wrapper then made exactly one attempt.

Sanitized docker-run command shape actually used:

~~~text
ProcessStartInfo:
  FileName: docker
  UseShellExecute: false
  Environment[MSSQL_SA_PASSWORD]: <IN_MEMORY_SECRET_VALUE>
  Arguments:
    run --detach --name <UNIQUE_PHASE0D_NAME>
    --pull never --restart no --network none
    --env ACCEPT_EULA=Y
    --env MSSQL_PID=Developer
    --env MSSQL_SA_PASSWORD
    mcr.microsoft.com/mssql/server@sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89
~~~

Docker received MSSQL_SA_PASSWORD only through the child ProcessStartInfo
environment and the bare `--env MSSQL_SA_PASSWORD` option. The detached
container ID was suppressed from retained evidence. After creation, the local
password character buffer was overwritten where practical and its reference
cleared.

Container and readiness observations:

~~~text
DOCKER_DAEMON=PASS
DOCKER_SERVER_VERSION=28.3.2
DOCKER_CONTEXT=desktop-linux
IMAGE_REFERENCE=mcr.microsoft.com/mssql/server@sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89
IMAGE_ID=sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89
IMAGE_DIGEST_VERIFIED=PASS
CONTAINER_NETWORK_MODE=none
PUBLISHED_HOST_PORTS=NONE
ATTACHED_VOLUMES=0
RESTART_POLICY=no
READINESS_POLL=13
READINESS_UTC=2026-08-29T23:37:45.2975530+00:00
SQL_READINESS_SECONDS=23.475
SQLCMD_PATH=/opt/mssql-tools18/bin/sqlcmd
SQLCMD_PATH_EXECUTABLE=PASS
~~~

Inside the container, Bash used the container's own startup variable as the
single credential source:

~~~bash
test -n "$MSSQL_SA_PASSWORD" || exit 91
export SQLCMDPASSWORD="$MSSQL_SA_PASSWORD"
exec /opt/mssql-tools18/bin/sqlcmd \
  -S tcp:127.0.0.1,1433 \
  -U sa \
  -C -b -l 15 -t 30 -r1 \
  -Q "SELECT 1 AS SmokeResult; SELECT @@VERSION AS SqlServerVersion;"
~~~

Exactly the two approved SELECT statements were submitted as one batch. No
native SQL Server or LocalDB instance was contacted. The command returned:

~~~text
SQLCMD_EXIT_CODE=1
Sqlcmd: Error: Microsoft ODBC Driver 18 for SQL Server : Login failed for user 'sa'..
SmokeResult=UNAVAILABLE
SQLSERVER_VERSION=UNAVAILABLE
SQLSERVER_EDITION=UNAVAILABLE
~~~

Relevant error-log lines, sanitized against secret values:

~~~text
Failed to open password policy registry path. Using default password policy values.
2026-08-29 23:37:44.38 spid46s     Password policy update was successful.
2026-08-29 23:37:47.22 Logon       Error: 18456, Severity: 14, State: 7.
2026-08-29 23:37:47.22 Logon       Login failed for user 'sa'. Reason: An error occurred while evaluating the password. [CLIENT: 127.0.0.1]
~~~

The finally block disposed the child process and removed the disposable
container. A fresh process then reported:

~~~text
CONTAINER_REMOVE_EXIT_CODE=0
PHASE0D_CONTAINER_COUNT=0
PRODGUARD_VOLUME_COUNT=0
PRODGUARD_NETWORK_COUNT=0
MSSQL_SA_PASSWORD_present=False
SQLCMDPASSWORD_present=False
OPENAI_API_KEY_present=True
OPENAI_API_KEY_non_empty=True
PASSWORD_VALUE_OUTPUT_TO_RETAINED_TRANSCRIPT=False
PASSWORD_FILE_OR_ARTIFACT_PERSISTED=False
PASSWORD_TRANSIENT_DOCKER_METADATA=UNTIL_CONTAINER_REMOVAL
PASSWORD_ABSENCE_FROM_RAW_INSPECT_CAPTURE=UNVERIFIED
CONTAINER_CLEANUP=PASS
SQL_SMOKE_RESULT=BLOCKED
~~~

Container removal makes the live container configuration unavailable; it is
not evidence of forensic erasure from Docker's lower-level storage. The SQL
smoke did not pass. Section C required an immediate BLOCKED stop, so no second
container and no current-key API request followed.

## Amendment, parameter, cost, and reviewer decisions

Current-key model verification did not run because the SQL gate failed.
Amendment 001 therefore remains unchanged and provisional. Amendment 002 was
not created. The governing specification's temperature-zero row remains
unsuperseded, and no model parameters are locked or finalized.

The provisional candidate remains Terra with reasoning effort medium,
temperature omitted, maximum 1,200 output tokens, one transport retry, zero
semantic retries, three evaluation runs, and at most one model call per system
per case per run. This is not a verified configuration.

The planning basis remains 12 cases x 2 systems x 3 runs = 72 calls:
$1.6128 per complete 72-call execution and $6.4512 for three complete
executions plus one 72-call development equivalent. Provider-measured usage and
actual cost for the newly authorized request are unavailable because it was not
made. The human-reported $10.00 balance exceeds the planning allowance
arithmetically, but current-key runtime access remains unverified.

**INDEPENDENT-MODEL REVIEW SUBSTITUTION — CLAUDE CODE**

Status: **PENDING DRAFT EVALUATION CORPUS**.

Claude Code was not invoked. This is not a second-human review, is weaker than
independent qualified-human review, and remains separate from the
qualified-human execution approval gate.

## Failures and human checkpoints

Failures:

1. The initial orchestration wrapper failed before docker-run because of a
   here-string delimiter collision; read-only checks proved no container or
   host credential variable had been created.
2. The one actual SQL container reached readiness, but the sole sqlcmd batch
   exited 1 with SQL Server error 18456, severity 14, state 7.
3. Strict zero-persistence was not achieved: bare Docker environment transfer
   necessarily created transient container metadata, and the retained command
   record cannot prove raw inspect capture excluded Config.Env.
4. Returned SQL smoke data, SQL Server runtime version, and edition are
   unavailable.
5. The SQL terminal stop left the newly authorized Terra request unused, so
   current-key returned model identity, request ID, provider usage, rate-limit
   metadata, and measured cost are unavailable.

Human checkpoints:

- Resolve the SQL Server authentication/password-evaluation failure before any
  further SQL attempt.
- Reconcile the strict no-persistence requirement with Docker's environment
  metadata behavior and retain field-scoped inspect commands in any future run.
- The newest API request authorization remains unused; Phase 0D's SQL-first
  stop condition prevented its use.
- Any further SQL container requires new explicit authorization because the
  one-container allowance was consumed.
- Evaluation-corpus drafting remains blocked.

## Scope confirmation and final result

No evaluation corpus, ProdGuard evaluation case, contract, fixture, label,
parser implementation, detector, deterministic rule, baseline runner, analysis
agent, sandbox executor, verifier, report generator, or UI was created.

Phase 0D is **BLOCKED**.
