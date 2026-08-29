# ProdGuard SQL - Phase 0C Codex trajectory

**Recorded:** 2026-08-29 (America/New_York)
**Workspace:** `C:\DEV\ProdGuardSQL`
**Result:** **BLOCKED**

This is a sanitized evidence record. It contains no API key, authorization
header, SQL password, private host/account name, or unredacted machine-specific
LocalDB label. No product implementation or evaluation corpus was created.

## Exact instruction received

```text
Continue ProdGuard SQL in:

C:\DEV\ProdGuardSQL

PHASE 0C — RESOLVE PHASE 0B BLOCKERS ONLY

The human has restored OpenAI API credits before this task begins.

Do not create:

- ProdGuard evaluation cases
- contracts
- fixtures
- labels
- detectors
- parser implementation
- deterministic rules
- baseline runner
- analysis-agent implementation
- sandbox executor
- verifier
- report generator
- UI

This phase is limited to:

1. sanitizing local Git history when safe;
2. proving SQL Server runtime connectivity;
3. verifying and locking the runtime model;
4. reconciling specification metadata;
5. documenting and committing the result.

============================================================
A. HUMAN APPROVALS AND REVISED SECURITY DECISION
============================================================

I approve exactly:

1. One additional disposable SQL Server smoke-test container using the already
   pulled and pinned image digest:

   mcr.microsoft.com/mssql/server@sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89

2. Execution of only:

   SELECT 1 AS SmokeResult;
   SELECT @@VERSION AS SqlServerVersion;

3. Removal of that container immediately after the smoke test.

4. One additional authenticated OpenAI Responses API smoke request using
   gpt-5.6-terra.

5. A local Git-history rewrite only if all of the following are true:

   - git remote -v reports no remote;
   - no remote-tracking branch exists;
   - there is no evidence either existing commit was pushed or shared through
     Git;
   - the rewrite is limited to redacting the machine-specific LocalDB instance
     label from reachable repository history.

Do not force-push anything.

REVISED PASSWORD POLICY

The prior “strictly in-memory only, never present in Docker metadata” condition
is withdrawn because the official SQL Server image requires
MSSQL_SA_PASSWORD as container environment configuration.

The approved replacement policy is:

- Generate a cryptographically random, strong, unique password per disposable
  container.
- Never print, echo, log, commit or write the password to a project file,
  command transcript, Markdown document, .env file or artifact.
- Do not place the literal password in the docker or sqlcmd command line.
- Pass it by inherited process environment without displaying its value.
- Acknowledge that it is transiently inspectable in Docker container metadata
  while the disposable container exists.
- Use only synthetic data.
- Publish no host port.
- Attach no volume.
- Remove the container immediately after the test.
- Clear relevant host-process environment variables in a finally block.
- Never use any native, LocalDB, employer, client or production credential.

============================================================
B. CONDITIONAL GIT-HISTORY SANITIZATION
============================================================

Run:

git status --short --branch
git remote -v
git branch -r
git log --oneline --decorate --all

Search all reachable commit content for the machine-specific LocalDB label
without repeating that label in the final report.

If and only if the repository has not been pushed and has no remote:

- rewrite the two local commits so the label is replaced everywhere by
  <REDACTED_LOCALDB_INSTANCE>;
- preserve all other content and authorship;
- do not create a backup branch or tag containing the unredacted value;
- do not force-push;
- do not run destructive garbage collection;
- verify that no reachable commit contains the label;
- update current documentation with the replacement initial and Phase 0B
  commit hashes;
- document that the previously reported hashes are superseded.

If a remote or published history is detected:

- do not rewrite;
- stop this subsection;
- report BLOCKED and request a separate human decision.

============================================================
C. SQL SERVER RUNTIME PROOF
============================================================

1. Confirm Docker remains healthy.

2. Start exactly one disposable container from the pinned digest.

Use:

- no published host port;
- no attached volume;
- network mode none;
- Developer edition;
- a cryptographically generated password passed by inherited environment;
- a unique container name for Phase 0C.

3. Wait until SQL Server reports readiness.

4. Before querying, verify that this executable exists:

   /opt/mssql-tools18/bin/sqlcmd

5. Connect inside the same container using the numeric loopback endpoint:

   tcp:127.0.0.1,1433

Do not use localhost.

Do not provide the literal password through the -P argument.

Prefer the supported SQLCMDPASSWORD environment mechanism, passed transiently
to the exec process without displaying the value.

Use appropriate options for:

- SQL authentication as sa;
- trusting the disposable container certificate;
- failing on SQL errors;
- a bounded login timeout.

6. Execute only:

   SELECT 1 AS SmokeResult;
   SELECT @@VERSION AS SqlServerVersion;

7. Record:

- sqlcmd exit code;
- SmokeResult;
- complete SQL Server version and edition;
- connection endpoint, excluding credentials;
- readiness time;
- confirmation that no host port and no volume were used.

8. In a finally block:

- clear MSSQL_SA_PASSWORD and SQLCMDPASSWORD from the host process;
- remove the container;
- verify the container is absent.

Do not claim PASS unless both SELECT statements actually return successfully.

If tcp:127.0.0.1,1433 fails:

- capture sanitized diagnostics;
- remove the container;
- stop as BLOCKED;
- do not try another container without new human approval.

============================================================
D. OPENAI MODEL VERIFICATION
============================================================

Confirm only that OPENAI_API_KEY is present. Never emit its value.

Make exactly one minimal Responses API request using:

- model: gpt-5.6-terra
- reasoning effort: none for this smoke request
- temperature: omitted
- max output tokens: 100
- tools: none
- web search: none
- file search: none
- store: false
- strict structured JSON output
- transport retries: 0
- no private or project-sensitive content

Record:

- HTTP status;
- x-request-id;
- requested model ID;
- response.model;
- provider-reported input/output/reasoning token usage;
- SDK version;
- safely available rate-limit metadata;
- sanitized failure details, if any.

If the response succeeds, lock this candidate configuration for both systems:

model: gpt-5.6-terra
reasoning_effort: medium
temperature: omitted
max_output_tokens: 1200
transport_retries: 1
semantic_retries: 0
evaluation_runs: 3
maximum_model_calls_per_system_per_case: 1

The same model and model parameters must be used for the simple baseline and
ProdGuard analysis agent.

The 72-call planning estimate is valid only under the one-call-per-system-per-
case rule:

12 cases × 2 systems × 3 runs = 72 model calls.

If implementation later exceeds that rule, measured call count and cost must
replace the 72-call estimate.

If the request fails:

- do not silently choose another model;
- report the exact sanitized reason;
- leave the model unlocked;
- stop as BLOCKED.

============================================================
E. SPECIFICATION AMENDMENTS
============================================================

Update docs/AMENDMENT_001_MODEL_ID.md after a successful API response.

Create:

docs/AMENDMENT_002_RUNTIME_PARAMETERS.md

It must explicitly reconcile the final specification’s old `temperature: 0`
row with the verified configuration:

- temperature is omitted;
- reasoning effort is medium for evaluation;
- N = 3;
- maximum one model call per system per case;
- baseline and ProdGuard use identical model parameters;
- prompt, schema and parameter hashes are recorded in every result;
- a future parameter change requires a new amendment and fresh evaluation.

Do not silently modify the governing specification without recording the
amendment.

============================================================
F. REVIEWER STATUS
============================================================

Retain:

INDEPENDENT-MODEL REVIEW SUBSTITUTION — CLAUDE CODE

Status:

PENDING DRAFT EVALUATION CORPUS

This remains:

- read-only;
- not a second-human review;
- weaker than independent qualified-human label review;
- separate from the qualified-human execution approval gate.

Do not invoke Claude Code in this phase.

============================================================
G. EVIDENCE, COMMIT AND STOP
============================================================

Update:

docs/PREFLIGHT.md

Create:

trajectories/build/PHASE_0C_CODEX.md

Record:

- exact instruction;
- revised credential decision;
- history-sanitization decision and result;
- SQL Server runtime proof;
- OpenAI model proof;
- amendments;
- approvals;
- sanitized failures;
- human checkpoints;
- confirmation that no evaluation corpus or detector exists.

Commit the completed Phase 0C documentation:

chore: resolve SQL sandbox and runtime model preflight

Required final report:

- PASS or BLOCKED;
- current branch and clean/dirty state;
- whether history was rewritten;
- current valid initial commit hash;
- current valid Phase 0B commit hash;
- Phase 0C commit hash;
- Docker state;
- SQL image digest;
- SQL runtime SELECT result;
- SQL Server version and edition;
- confirmation that the smoke container was removed;
- requested and returned OpenAI model;
- token usage;
- locked model parameters;
- current cost estimate and its one-call assumption;
- reviewer status;
- confirmation that no detector exists;
- confirmation that no ProdGuard evaluation case exists.

End with exactly one of:

READY FOR EVALUATION CORPUS DRAFTING

or

BLOCKED

Stop after the report.
```

## Approvals and revised credential decision

The instruction authorized one container, exactly two SELECT statements,
immediate removal, one additional OpenAI request, and a conditional local-only
history rewrite. It withdrew the impossible no-Docker-metadata condition and
explicitly accepted transient inspectability while the container existed.

The SQL password was generated from 192 random bits plus guaranteed complexity
characters. Its literal value was never printed, logged, written to a project
file, put in a Docker/`sqlcmd` argument, or committed. Bare inherited
`MSSQL_SA_PASSWORD` and `SQLCMDPASSWORD` names were used. Container readiness
supports delivery of the former; the login failure means delivery/equivalence
of the latter was not proven. No native SQL Server, LocalDB, employer, client,
or production credential/data was touched.

## History-sanitization decision and result

Required read-only commands returned a clean `main`, no remotes, no
remote-tracking branches, and exactly the two expected commits. Additional
checks found no upstream, push configuration, tags, stash, remote refs/logs, or
push reflog action. The label existed five times only in the root commit's two
documentation files.

The conditional rewrite therefore proceeded. It replaced only those five
values with `<REDACTED_LOCALDB_INSTANCE>`, preserved author/committer identities,
dates and messages, reused the exact Phase 0B tree, created no backup ref/tag,
and ran no garbage collection.

Sanitized command record:

```powershell
git worktree add --detach C:\DEV\ProdGuardSQL\.phase0c-history-rewrite 3919fff40e62a3ffee5070abcd0ba1846f1b8048
git -C C:\DEV\ProdGuardSQL\.phase0c-history-rewrite add -- docs/PREFLIGHT.md trajectories/build/PHASE_0A_CODEX.md
git -C C:\DEV\ProdGuardSQL\.phase0c-history-rewrite commit --amend --no-edit --no-gpg-sign --no-verify
git commit-tree <original-phase0b-tree> -p d23556ec82eb0dae8cfa8c76fcde486ea7fcc6a9 -m "chore: verify SQL Server sandbox and runtime model preflight"
git update-ref -m "Phase 0C: redact machine-specific LocalDB label" refs/heads/main 9456f2bff1b90a93a48db876cec6a520e8495eb6 0f3540ee404ebecc3d2eb15c3ea60e3292908982
git worktree remove -- C:\DEV\ProdGuardSQL\.phase0c-history-rewrite
git reflog expire --expire=never --expire-unreachable=now --all
```

The author/committer environment used to reproduce metadata is intentionally
not expanded here because names and email addresses are private machine/user
information. Boolean comparisons verified every field against its source
commit before `main` moved. The following is the immediate post-rewrite,
pre-Phase-0C-documentation-commit snapshot:

```text
Superseded initial: 3919fff40e62a3ffee5070abcd0ba1846f1b8048
Current initial:    d23556ec82eb0dae8cfa8c76fcde486ea7fcc6a9
Superseded Phase 0B: 0f3540ee404ebecc3d2eb15c3ea60e3292908982
Current Phase 0B:    9456f2bff1b90a93a48db876cec6a520e8495eb6

ref_and_reflog_reachable_commit_count=2
reachable_commits_with_label=0
codex_tree_ref_label_hits=0
backup_or_remote_ref_count=0
garbage_collection_run=False
working_tree_clean=True
```

Superseded objects remain locally and may be forensically recoverable as
unreachable Git objects because the instruction prohibited destructive garbage
collection.

## SQL Server commands and result

The first image check used:

```powershell
docker image inspect --format '{{join .RepoDigests ","}}|{{.Id}}' mcr.microsoft.com/mssql/server@sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89
```

Docker rejected that template before `docker run`; no container existed. The
corrected check used `{{.Id}}` and matched the pinned digest.

The one approved container used the following sanitized command shape; the
bare password variable name caused Docker to inherit the child-process value:

```powershell
docker run --detach --name prodguard-sqlserver-smoke-phase0c-a2a055799c884e5daca663665508bee2 --pull never --restart no --network none --memory 4g --cpus 2 --env ACCEPT_EULA=Y --env MSSQL_PID=Developer --env MSSQL_SA_PASSWORD mcr.microsoft.com/mssql/server@sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89
```

After readiness and executable checks, exactly one query command was attempted:

```powershell
docker exec --env SQLCMDPASSWORD prodguard-sqlserver-smoke-phase0c-a2a055799c884e5daca663665508bee2 /opt/mssql-tools18/bin/sqlcmd -S tcp:127.0.0.1,1433 -U sa -C -b -l 15 -t 30 -r1 -w 4096 -y 4096 -Q "SELECT 1 AS SmokeResult;`nSELECT @@VERSION AS SqlServerVersion;"
```

Sanitized result:

```text
DOCKER_DAEMON=PASS
DOCKER_VERSION=client=28.3.2 server=28.3.2
DOCKER_CONTEXT=desktop-linux
IMAGE_DIGEST_VERIFIED=PASS
CONTAINER_NETWORK_MODE=none
HOST_PORTS_PUBLISHED=NONE
ATTACHED_MOUNT_COUNT=0
READINESS_LOG_POLL=7
READINESS_OBSERVED_UTC=2026-08-29T21:36:35.0716618+00:00
READINESS_SECONDS=14.686
SQLCMD_PATH=/opt/mssql-tools18/bin/sqlcmd
SQLCMD_EXECUTABLE=PASS
CONNECTION_ENDPOINT=tcp:127.0.0.1,1433
SQLCMD_EXIT_CODE=1
SQLCMD_OUTPUT_BEGIN
Sqlcmd: Error: Microsoft ODBC Driver 18 for SQL Server : Login failed for user 'sa'..
SQLCMD_OUTPUT_END
SMOKE_RESULT_RETURNED=False
SQLSERVER_VERSION_RETURNED=False
SQLSERVER_EDITION_RETURNED=False
SMOKE_CONTAINER_REMOVE_EXIT=0
SMOKE_CONTAINER_REMAINING_COUNT=0
SMOKE_CONTAINER_ABSENT=True
SQL_SMOKE_OVERALL=False
```

Neither SELECT executed. No retry or second container was attempted. Inside the
child process, null assignment did not make the PowerShell environment provider
report either entry absent; this cleanup limitation is preserved in
`docs/PREFLIGHT.md`. The child process then exited, and a fresh process confirmed
both temporary variable names absent. The container was removed and
independently verified absent.

## OpenAI model and amendments

The numeric TCP endpoint itself responded with a SQL Server authentication
rejection. I interpreted the condition "if `tcp:127.0.0.1,1433` fails" as an
endpoint-transport failure, not an authentication failure. This interpretation
is disclosed because the wording is procedurally ambiguous; it does not change
the blocked SQL result. Exactly one additional no-retry OpenAI Responses API
request was made. The request call, executed by the ignored `.venv` Python
interpreter from a script provided on standard input, was:

```python
client = OpenAI(api_key=os.environ["OPENAI_API_KEY"], max_retries=0)
client.responses.with_raw_response.create(
    model="gpt-5.6-terra",
    reasoning={"effort": "none"},
    max_output_tokens=100,
    tools=[],
    store=False,
    input="Return the required structured status object.",
    text={"format": {
        "type": "json_schema",
        "name": "phase0c_status",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {"status": {"type": "string", "enum": ["ok"]}},
            "required": ["status"],
            "additionalProperties": False,
        },
    }},
)
```

Sanitized output:

```text
OPENAI_API_KEY_present=True
timestamp_utc=2026-08-29T21:48:59.405978+00:00
http_status=429
x_request_id=req_c8e97af31f7a438398918ea7effc98f2
error_type=RateLimitError
provider_error_type=insufficient_quota
provider_error_code=credit_balance_exhausted
requested_model=gpt-5.6-terra
returned_model=unavailable
sdk_version=3.6.0
structured_output=strict_json_schema
input_tokens=unavailable
output_tokens=unavailable
reasoning_tokens=unavailable
safe_rate_limit_headers=unavailable
prompt_sha256=81a5e98cd1a2a3930a543fbb29f44503864be5133430459c8fe92e539192a870
schema_sha256=8e6ecfaa86e29d7c63bb937d3f0f27b8243a39b9ef13fc77181dc937f1693ea8
parameter_sha256=7b65fd2f9ee487cc413f5081f8808453e429661edb6388e748ec5cb766743342
```

The hashes use UTF-8. Schema and parameter-record JSON were serialized with
lexicographically sorted keys at every level and separators `,` and `:` with no
added whitespace. The exact canonical parameter-record preimage was:

```json
{"max_output_tokens":100,"model":"gpt-5.6-terra","prompt_sha256":"81a5e98cd1a2a3930a543fbb29f44503864be5133430459c8fe92e539192a870","reasoning_effort":"none","schema_sha256":"8e6ecfaa86e29d7c63bb937d3f0f27b8243a39b9ef13fc77181dc937f1693ea8","store":false,"temperature":"omitted","tools":[],"transport_retries":0}
```

No second request or alternate model was attempted. `gpt-5.6-terra` remains an
unverified candidate. Official OpenAI documentation was rechecked for the exact
model, Responses API, and Structured Outputs before the request. That check
preserved the explicit model and did not cause an alternate model choice.

Amendment 001 remains provisional and was left unchanged because section E
authorized updating it only after a successful API response. The Phase 0C
failure is recorded here and in `docs/PREFLIGHT.md`. Amendment 002 was not
created because there is no successful provider response or verified parameter
set to reconcile.
The estimate remains provisional: `$1.6128` per complete 72-call evaluation
execution and `$6.4512` total allowance for three complete executions plus one
72-call development equivalent. Each complete execution is valid only under
`12 cases x 2 systems x 3 runs`, with at most one model call per system per case
per run; measured calls and cost must replace it if implementation exceeds that
rule.

## Reviewer status

**INDEPENDENT-MODEL REVIEW SUBSTITUTION — CLAUDE CODE**

Status: **PENDING DRAFT EVALUATION CORPUS**.

It remains read-only, is not a second-human review, is weaker than independent
qualified-human label review, and is separate from the qualified-human
execution approval gate. Claude Code was not invoked.

## Failures and human checkpoints

Failures:

1. A read-only image-inspection format failed before container creation; the
   corrected ID-only check passed without consuming the container approval.
2. The one container reached readiness, but SQL authentication failed and both
   SELECT results remained absent.
3. In-child environment-provider checks reported the variable entries present
   after null assignment; process exit and a fresh-process check proved they did
   not persist beyond the child process.
4. The one additional OpenAI request returned HTTP 429
   `insufficient_quota` / `credit_balance_exhausted`; no returned model or
   provider token usage exists.

Human checkpoints:

- One new container is required for any further SQL proof and needs new human
  approval.
- A revised, verified secret-transfer approach is required before that retry.
- The additional authenticated API request has been used; any retry requires
  new human approval and verified API billing/credit availability.
- Corpus drafting and reviewer execution remain blocked.

## Scope confirmation and final result

No evaluation corpus, ProdGuard evaluation case, contract, fixture, label,
detector, parser implementation, deterministic rule, baseline runner, analysis
agent, sandbox executor, verifier, report generator, or UI was created.

Reachable history sanitization passed. SQL runtime proof and model lock did not.
Phase 0C is **BLOCKED**.
