# ProdGuard SQL - Phase 0B Codex trajectory

> **Phase 0C reachable-history notice (2026-08-29):** Hashes recorded below were
> valid when Phase 0B ran but are superseded after the approved local-only
> redaction rewrite. The current valid initial commit is
> `d23556ec82eb0dae8cfa8c76fcde486ea7fcc6a9`; the current valid Phase 0B commit
> is `9456f2bff1b90a93a48db876cec6a520e8495eb6`.

**Recorded:** 2026-08-29 (America/New_York)
**Workspace:** `C:\DEV\ProdGuardSQL`
**Result:** **BLOCKED**

This is a sanitized, documentation-only execution record. It contains no API
key, authorization header, SQL password, private host name, Windows account
name, native SQL Server instance name, or LocalDB instance name. No ProdGuard
implementation or evaluation case was created.

## Instruction received

The following is the exact text supplied for Phase 0B:

```text
Continue ProdGuard SQL in:

C:\DEV\ProdGuardSQL

PHASE 0B — RECOVER INFRASTRUCTURE PREFLIGHT, ESTABLISH PROVENANCE,
AND LOCK THE RUNTIME MODEL

HUMAN APPROVALS FOR THIS PHASE

I have manually started Docker Desktop.

I approve the following narrowly scoped actions:

1. Pull the official image
   mcr.microsoft.com/mssql/server:2022-latest
   only after the Docker daemon is proven healthy.

2. Start one disposable SQL Server smoke-test container using only synthetic
   data and an in-memory generated password that is never printed, logged,
   persisted, or committed.

3. Execute only harmless environment-validation statements such as:
   SELECT 1
   SELECT @@VERSION

4. Remove the smoke-test container after validation.

5. Make one minimal authenticated OpenAI Responses API call using the existing
   OPENAI_API_KEY. Never display, echo, read back, log, or persist the key.

Do not contact either existing native SQL Server service or either LocalDB
instance.

Do not create evaluation cases or product implementation in this phase.

============================================================
A. ESTABLISH THE PRE-IMPLEMENTATION REPOSITORY BOUNDARY
============================================================

1. Reinspect:

   git status --short --branch
   git branch --show-current
   git rev-parse HEAD

2. Create a suitable root .gitignore covering at least:

   .env
   .env.*
   !.env.example
   __pycache__/
   *.pyc
   .pytest_cache/
   pytest-cache-files-*/
   .venv/
   venv/
   build/
   dist/
   *.log
   .secrets/
   artifacts/results/*
   !artifacts/results/.gitkeep
   artifacts/trajectories/*
   !artifacts/trajectories/.gitkeep

3. The original frontier-kit.zip may be retained as source provenance.

4. In the extracted working tree, remove only generic generated caches,
   generated stub results, and generated sample trajectories that are not
   required source files. Do not present them as ProdGuard evidence.

5. Create docs/PROVENANCE.md.

   It must state accurately:

   - The Frontier kit was imported during the hackathon before
     ProdGuard-specific implementation.
   - It contained generic scaffolding, templates, stub agents, placeholder
     evaluation cases, and generated sample outputs.
   - None of those generic outputs are ProdGuard evaluation evidence.
   - PRODGUARD_SPEC_V2_FINAL.md and IMPLEMENTATION_HANDOFF.md govern the
     ProdGuard-specific work.
   - The source ZIP hash and import date.
   - The official problem PDF source and local hash.
   - What, if anything, genuinely existed before the competition.

   Do not call challenge-period material “pre-competition prior art.”

6. Rename master to main before the first commit unless doing so would damage an
   existing dependency.

7. Create the first commit:

   chore: record challenge-period scaffold and Phase 0A preflight

8. Report the initial commit hash.

============================================================
B. RERUN DOCKER AND WSL PREFLIGHT
============================================================

Run and preserve complete outputs:

docker version
docker info --format "{{.ServerVersion}}"
docker context show
docker ps
wsl --status
wsl -l -v

Docker passes only when server information is returned successfully.

If Docker is still unhealthy:

- record the exact error;
- do not touch native SQL Server or LocalDB;
- stop this phase as BLOCKED.

============================================================
C. VERIFY THE SQL SERVER 2022 CONTAINER PATH
============================================================

Only after Docker passes:

1. Pull:

   docker pull mcr.microsoft.com/mssql/server:2022-latest

2. Record:

   - resolved repository digest;
   - image ID;
   - image creation metadata;
   - local image size;
   - pull completion status.

3. Start one temporary smoke-test container.

Security requirements:

- Generate a compliant SA password in process memory.
- Do not print the password.
- Do not place it in command output, Markdown, Git, environment files,
  transcript text, shell history, or artifacts.
- Do not bind to an occupied port.
- Do not use a production or employer database.
- Use only a new disposable container and synthetic empty database context.

4. Wait for SQL Server readiness.

5. Run only:

   SELECT 1;
   SELECT @@VERSION;

6. Record the SQL Server edition/version without recording credentials.

7. Remove the temporary container and verify it no longer exists.

8. Do not create ProdGuard cases, fixtures, or submitted-script execution yet.

============================================================
D. VERIFY OPENAI API ACCESS AND LOCK A MODEL CANDIDATE
============================================================

1. Confirm only that OPENAI_API_KEY is present. Never expose its value.

2. Candidate model:

   gpt-5.6-terra

3. Make one minimal authenticated Responses API request using:

   - the current official OpenAI Python SDK;
   - strict structured JSON output;
   - no web search;
   - no file search;
   - no tools;
   - no private or project-sensitive prompt content;
   - a maximum output of no more than 100 tokens for the smoke test.

4. Record:

   - success or exact sanitized failure;
   - HTTP status;
   - x-request-id, when returned;
   - requested model ID;
   - response.model;
   - provider-reported input/output/reasoning token usage;
   - installed OpenAI SDK version;
   - account rate-limit metadata when safely available.

5. Do not expose the API key or authorization header.

6. If gpt-5.6-terra is unavailable:

   - do not silently choose another model;
   - inspect the accessible model list;
   - report suitable accessible alternatives;
   - stop for human selection.

7. If successful, propose this identical configuration for both the direct-prompt
   baseline and the ProdGuard analysis agent:

   model: gpt-5.6-terra
   reasoning_effort: medium
   temperature: omitted unless the verified API explicitly supports it
   max_output_tokens: 1200
   transport_retries: 1
   semantic_retries: 0
   evaluation_runs: 3

8. Do not fabricate a dated snapshot.

If the provider exposes no dated model ID, create:

docs/AMENDMENT_001_MODEL_ID.md

It must explain:

- the final spec requested a dated snapshot;
- the provider currently exposes the accepted model ID without a dated suffix;
- reproducibility will instead pin the exact requested and returned model IDs,
  SDK version, parameters, prompt hash, request metadata, and retrieval date.

9. Record current official input and output token rates and the retrieval date.

10. Estimate:

   - one 72-call evaluation run;
   - three complete evaluation runs;
   - a reasonable development allowance;

using clearly stated token assumptions.

============================================================
E. RESOLVE THE LABEL-REVIEWER PLAN
============================================================

Set the evaluation-label review plan to:

INDEPENDENT-MODEL REVIEW SUBSTITUTION — CLAUDE CODE

Document plainly:

- Claude Code will review all twelve draft cases and labels read-only.
- Claude Code did not author those cases.
- This is not a second-human review.
- It is weaker than independent qualified-human review.
- It does not replace the qualified human approval gate before consequential
  SQL execution.

The actual review remains pending until the twelve cases are drafted.

============================================================
F. UPDATE EVIDENCE AND COMMIT PHASE 0B
============================================================

Update:

docs/PREFLIGHT.md

Create:

trajectories/build/PHASE_0B_CODEX.md

Preserve:

- exact instructions;
- commands;
- sanitized outputs;
- approvals;
- failures;
- Docker digest;
- SQL Server smoke-test result;
- API smoke-test result;
- model decision or blocker;
- cost assumptions;
- human checkpoints.

Create a second commit:

chore: verify SQL Server sandbox and runtime model preflight

Required final report:

- PASS/BLOCKED verdict
- initial provenance commit hash
- Phase 0B commit hash
- Docker client and server versions
- SQL Server image digest
- smoke-container result
- confirmation that the temporary container was removed
- OpenAI model requested and returned
- SDK version
- API usage from the smoke call
- model configuration proposed
- reviewer plan
- current Git status
- confirmation that no detector exists
- confirmation that no ProdGuard evaluation case exists

End with exactly one of:

READY FOR EVALUATION CORPUS DRAFTING

or

BLOCKED

Stop. Do not create evaluation cases or begin implementation.
```

## Approvals and enforced boundaries

The instruction itself approved exactly one official-image pull, one disposable
SQL Server smoke container, only the two listed harmless SELECT statements,
container removal, and one minimal authenticated OpenAI Responses request. It
did not authorize a second container or second API request.

No native SQL Server service or LocalDB instance was contacted. No host port,
volume, submitted script, ProdGuard fixture, evaluation case, detector, parser,
rule, runner, analysis agent, executor, verifier, ProdGuard report generator or
product report, or UI was created.

## A. Repository boundary and initial commit

Commands run before the first commit:

```powershell
git status --short --branch
git branch --show-current
git rev-parse HEAD
```

The complete outputs, including the expected unborn-HEAD error, are preserved
in `docs/PREFLIGHT.md` section 9. The branch was initially `master` with no
commit.

Created or changed only for provenance and repository hygiene:

- root `.gitignore`;
- `docs/PROVENANCE.md`;
- an explicit imported-template banner in
  `frontier-kit/docs/PRIOR_ART.md`.

The source archive was retained unchanged. Its SHA-256 is:

```text
4F91FFC88E9A6F23C3F84B5B652D54D8DD3B253CABD59E56C1F93B1B2BF02D86
```

The official problem PDF's local SHA-256 is:

```text
BE811A1D09EBEDEF2FC853544132B287924FD0F76D04301EA554B4C7E2D88FC4
```

An initial broad PowerShell deletion attempt was rejected by the execution
policy before it ran; it caused no filesystem change. Cleanup then used an
exact, reviewable dry run followed by the same exact target set:

```powershell
git clean -ndX -- frontier-kit/.pytest_cache frontier-kit/pytest-cache-files-kt3g7y2p frontier-kit/artifacts/results frontier-kit/artifacts/trajectories
git clean -fdX -- frontier-kit/.pytest_cache frontier-kit/pytest-cache-files-kt3g7y2p frontier-kit/artifacts/results frontier-kit/artifacts/trajectories
```

The cleanup removed 3 pytest cache files, 3 generic generated result files, and
97 generic sample trajectory JSONL files. Both artifact `.gitkeep` files and
all 37 source/template files were preserved. The branch and commit commands
were:

```powershell
git branch -m main
git add -- .
git commit -m "chore: record challenge-period scaffold and Phase 0A preflight"
```

Result:

```text
3919fff40e62a3ffee5070abcd0ba1846f1b8048
chore: record challenge-period scaffold and Phase 0A preflight
```

## B. Docker and WSL recovery

Commands run exactly as requested:

```powershell
docker version
docker info --format "{{.ServerVersion}}"
docker context show
docker ps
wsl --status
wsl -l -v
```

The complete outputs are preserved verbatim in `docs/PREFLIGHT.md` section 10.
The checks returned Docker client 28.3.2, Docker Engine server 28.3.2, active
context `desktop-linux`, and a responsive daemon. Ubuntu and docker-desktop
were both running as WSL version 2 distributions. Docker status: **PASS**.

## C. SQL Server 2022 image and smoke container

After the daemon passed, the approved pull command was run:

```powershell
docker pull mcr.microsoft.com/mssql/server:2022-latest
```

It completed successfully and resolved:

```text
Repository digest: mcr.microsoft.com/mssql/server@sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89
Image ID: sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89
Created: 2026-07-08T06:44:23.764648349Z
OS/architecture: linux/amd64
Image-inspect content size: 624874967 bytes
Docker local unpacked size: 2.34 GB
Docker local unique size: 2.339 GB
```

The full pull output and sanitized image metadata are preserved in
`docs/PREFLIGHT.md` section 11.

Read-only metadata commands used after the pull included:

```powershell
docker image inspect mcr.microsoft.com/mssql/server:2022-latest
docker image ls mcr.microsoft.com/mssql/server:2022-latest
docker system df -v
```

The raw `docker system df -v` response also described unrelated local Docker
objects. Only the SQL image's sanitized size evidence is retained here and in
the preflight report to honor the private-machine-information redaction rule.

The password was generated with a cryptographic RNG in the PowerShell process,
assigned to the process environment only long enough for Docker to inherit it,
never printed, and removed from that process in `finally`. Docker nevertheless
stored the inherited environment value in inspectable container configuration
until the container was removed. That transient metadata persistence did not
meet the strict in-memory-only/no-persistence approval condition. The sanitized
command form was:

```powershell
docker run --detach --name prodguard-sqlserver-smoke-phase0b --network none --memory 4g --cpus 2 --env ACCEPT_EULA=Y --env MSSQL_PID=Developer --env MSSQL_SA_PASSWORD mcr.microsoft.com/mssql/server@sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89
docker logs prodguard-sqlserver-smoke-phase0b
docker exec prodguard-sqlserver-smoke-phase0b /opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -P [PROCESS-MEMORY VALUE REDACTED] -C -b -Q "SELECT 1; SELECT @@VERSION;"
docker rm --force prodguard-sqlserver-smoke-phase0b
docker ps --all --filter name=prodguard-sqlserver-smoke-phase0b --format "{{.Names}}"
```

The password placeholder above documents redaction and was not the literal
argument. The runtime output was:

```text
SMOKE_CONTAINER_STARTED=PASS
HOST_PORTS_PUBLISHED=NONE
CONTAINER_NETWORK=none
SQL_READY=PASS (log poll 5)
SQLCMD_PATH=/opt/mssql-tools18/bin/sqlcmd
SQL validation failed: Microsoft ODBC Driver 18 login timeout; TCP Provider error 0x2AFA; localhost not found or accessible.
SMOKE_CONTAINER_REMOVE_EXIT=0
SMOKE_CONTAINER_REMOVED=PASS
SMOKE_CONTAINER_MATCH_COUNT=0
SMOKE_CONTAINER_ABSENT=PASS
```

The image started and SQL Server announced readiness, but `sqlcmd` could not
resolve/connect to the hostname `localhost` in the container configured with
`--network none`. This run does not prove that the network mode caused the
failure; no authorized second container was available to isolate the cause. The
only query text presented was exactly `SELECT 1; SELECT @@VERSION;`; neither
statement reached SQL Server, no row was returned, and no SQL state changed.
Runtime version proof is therefore **BLOCKED**. The single approved container
was removed and no retry occurred. Its current Docker configuration is absent;
no claim is made about lower-level Docker storage remnants.

## D. OpenAI API and model candidate

Only the presence of `OPENAI_API_KEY` was tested; the result was `True` and its
value was never read back or emitted. The current OpenAI Python SDK 3.6.0 was
installed into ignored `.venv` isolation and invoked once. The exact retained
request configuration was:

```powershell
python -c "import openai; print(openai.__version__)"
python -m pip install --dry-run --upgrade openai
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install openai==3.6.0
.\.venv\Scripts\python.exe -
```

The last command consumed a one-off inline Python program; no API script was
persisted. Shell-wrapper details not retained in the durable tool output are not
reconstructed. The exact semantic request parameters and sanitized result are
preserved below; the structured schema itself was not persisted because the
provider rejected the request before creating a response.

```yaml
endpoint: POST /v1/responses
model: gpt-5.6-terra
reasoning_effort: none
max_output_tokens: 100
temperature: omitted
tools: []
store: false
structured_output: strict JSON Schema
transport_retries: 0
prompt_text: "Return the required structured status object."
prompt_sha256: 81a5e98cd1a2a3930a543fbb29f44503864be5133430459c8fe92e539192a870
```

No web search, file search, other tool, or sensitive prompt content was sent.
The prompt hash corresponds to the neutral text retained in the sanitized
preflight record. The one request returned:

```text
success: false
HTTP status: 429
error type: RateLimitError
provider error type: insufficient_quota
provider error code: credit_balance_exhausted
x-request-id: req_0458d75875fd419ebc90720564a587d6
requested model: gpt-5.6-terra
response.model: unavailable
input/output/reasoning usage: unavailable
safe rate-limit metadata: unavailable
SDK: 3.6.0
```

This was a credit/billing failure, not model-unavailability evidence. A model
list call would have been a second authenticated request and was not made. The
candidate is proposed but not locked:

```yaml
model: gpt-5.6-terra
reasoning_effort: medium
temperature: omitted
max_output_tokens: 1200
transport_retries: 1
semantic_retries: 0
evaluation_runs: 3
```

`docs/AMENDMENT_001_MODEL_ID.md` records that the governing specification asks
for a dated snapshot, while the official provider documentation retrieved on
2026-08-29 exposes only the undated ID. It defines the replacement evidence to
pin after a successful call without fabricating a dated identifier.

## E. Cost assumptions and reviewer plan

Official rates retrieved 2026-08-29 were $2.00 per million uncached input
tokens and $12.00 per million output tokens, including reasoning tokens, for
standard short-context processing. Estimates assume 4,000 uncached input and a
full 1,200 output tokens per call, with no tools or cache discount:

```text
Per call:                         $0.0224
One 72-call evaluation run:      $1.6128 (~$1.61)
Three runs / 216 calls:          $4.8384 (~$4.84)
Development allowance (72 calls): $1.6128 (~$1.61)
Total planning allowance:        $6.4512 (~$6.45)
```

These are planning estimates, not measured spend. Provider-reported usage was
unavailable from the failed smoke call.

The review plan is **INDEPENDENT-MODEL REVIEW SUBSTITUTION — CLAUDE CODE**.
Claude Code will review all twelve future draft cases and labels read-only and
will not author them. This is not a second-human review, is weaker than
independent qualified-human review, and does not replace qualified human
approval before consequential SQL execution. The review remains pending; no
case exists yet.

## Failures and human checkpoints

Failures encountered:

1. A broad cleanup command was rejected before execution; exact-target
   `git clean` was dry-run and then used safely.
2. Docker stored the inherited password environment value in inspectable
   container configuration until removal, violating the strict in-memory-only
   condition even though no value was printed or committed.
3. The one SQL smoke container reached readiness, but its `localhost`
   connection failed while configured with `--network none`; the cause was not
   isolated, and the container was removed and verified absent.
4. The one OpenAI request returned HTTP 429 because the API credit balance was
   exhausted; no model identity or token usage was returned.

Human checkpoints:

- The image pull, one container, two SELECT statements, container removal, and
  one authenticated API request were explicitly approved in the instruction.
- A corrected SQL smoke requires explicit approval for one new disposable
  container because the approved count is exhausted.
- A successful model verification requires restored OpenAI API billing/credits
  and explicit approval for a new authenticated request.
- The future twelve-case reviewer substitution is disclosed and remains
  pending; it is not represented as a human review.

## Final result

Docker and image acquisition passed. SQL runtime-query proof, authenticated
model identity, model lock, and the strict password-handling condition did not
pass. No unapproved retry was attempted. No ProdGuard detector exists. No
ProdGuard evaluation case exists. The Phase 0B result is **BLOCKED**.
