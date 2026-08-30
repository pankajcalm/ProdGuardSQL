# ProdGuard SQL - Phase 0A local preflight

> **Phase 0C reachable-history notice (2026-08-29):** The initial and Phase 0B
> commits were locally rewritten under explicit approval to redact one
> machine-specific LocalDB label. Hashes anywhere in the earlier Phase 0B
> section are historical and superseded. The current valid initial commit is
> `d23556ec82eb0dae8cfa8c76fcde486ea7fcc6a9`; the current valid Phase 0B commit
> is `9456f2bff1b90a93a48db876cec6a520e8495eb6`. See section 16.

**Captured:** 2026-08-29 16:17:16 -04:00 (America/New_York)
**Working directory:** `C:\DEV\ProdGuardSQL`
**Phase:** 0A - local preflight only
**Overall result:** **BLOCKED**

This was an inspection-only product preflight. Git was initialized because the
root folder was not a repository, as expressly authorized by the phase
instruction. No product functionality, detector, parser, rule, runner, agent,
sandbox executor, verifier, report generator, UI, evaluation case, label, or
credential was created. No submitted SQL was executed. No database connection
was attempted. No container, service, WSL distribution, LocalDB instance, or
existing SQL Server instance was started, stopped, deleted, or modified. No
image was pulled and no authenticated model call was made.

Private Windows account, host, user-profile, and named-instance identifiers are
redacted. API-key values were never read or printed. The required WSL commands
write UTF-16 console text; their complete textual output is decoded below so it
is readable, with no textual content omitted.

## Status summary

| Gate | Status | Evidence |
| --- | --- | --- |
| Docker CLI | PRESENT | Docker CLI 28.3.2, API 1.51 |
| Docker daemon | **BLOCKED** | All server calls fail because the `dockerDesktopLinuxEngine` named pipe is absent |
| Official SQL Server 2022 Docker sandbox feasibility | **BLOCKED** | Daemon unhealthy; image availability and digest not checked; container not started |
| WSL2 | PASS (availability only) | WSL 2.5.10.0; default version 2; Ubuntu and docker-desktop distributions exist but are stopped |
| LocalDB | AVAILABLE AS A DEVELOPMENT FALLBACK CANDIDATE | Two instances exist and are stopped; use would require an explicit reproduction-design amendment |
| Other SQL Server | PRESENT BUT OUT OF SCOPE | Two running SQL Server 2022 Database Engine services found; no connection attempted |
| TCP 1433 | AVAILABLE AT CAPTURE TIME | No listening TCP endpoint found |
| API key names | PARTIAL | `OPENAI_API_KEY` present; `ANTHROPIC_API_KEY` absent; values not read |
| Runtime model identity | **UNVERIFIED** | No authenticated call permitted in Phase 0A |
| Evaluation-set reviewer | **UNRESOLVED** | No second human reviewer claimed |

## 1. Project inspection

### Working directory and directory tree

The initial Phase 0A audit covered every one of the 144 imported files outside `.git`
internals: four top-level artifacts and 140 extracted frontier-kit files. The
ZIP contains those same 140 files byte-for-byte. The two Phase 0A Markdown files
shown below were then created and read back for verification.

```text
C:\DEV\ProdGuardSQL
|-- .git\                                      initialized in Phase 0A; metadata omitted
|-- PRODGUARD_SPEC_V2_FINAL.md
|-- IMPLEMENTATION_HANDOFF.md
|-- micro1 - First Hackathon97ce7c5.pdf       10 pages
|-- frontier-kit.zip                           140 file entries, all match extracted copies
|-- docs\
|   `-- PREFLIGHT.md                            created in Phase 0A
|-- trajectories\
|   `-- build\
|       `-- PHASE_0A_CODEX.md                  created in Phase 0A
`-- frontier-kit\
    |-- .env.example
    |-- .gitignore
    |-- Dockerfile
    |-- Makefile
    |-- pyproject.toml
    |-- requirements.lock
    |-- README.md
    |-- .pytest_cache\                         3 imported cache files
    |-- pytest-cache-files-kt3g7y2p\           imported empty cache directory
    |-- artifacts\
    |   |-- results\                           2 JSON, 1 generated Markdown, .gitkeep
    |   `-- trajectories\                      97 JSONL, .gitkeep
    |-- docs\                                  11 Markdown templates/guides
    |-- evals\                                 runner.py, compare.py, tasks.yaml, __init__.py
    |-- prompts\                               baseline.md, advanced.md
    |-- src\                                   8 substantive Python files, __init__.py
    `-- tests\                                 test_harness.py, __init__.py
```

Full-file checks:

- `frontier-kit.zip` has 140 file entries; all 140 extracted files have matching
  SHA-256 hashes. The archive also has 11 directory entries.
- All 97 trajectory JSONL files were read and parsed: 657 nonblank records, zero
  JSON parse errors, and 97 unique run IDs.
- The only PDF is `micro1 - First Hackathon97ce7c5.pdf`. All 10 pages were
  text-extracted, rendered, and visually inspected. Its SHA-256 is
  `BE811A1D09EBEDEF2FC853544132B287924FD0F76D04301EA554B4C7E2D88FC4`.
- The PDF is micro1-branded and has metadata title `micro1 - Hackathon Uno`, but
  the local file has no signature, attachments, XMP/custom metadata, or source
  URL. It is treated as official because the governing instruction designates
  it as such; local provenance cannot be independently authenticated.

### Git state

The initial commands and outputs were:

```powershell
git rev-parse --is-inside-work-tree
```

```text
fatal: not a git repository (or any of the parent directories): .git
```

Exit code: `128`.

Because the folder was not a repository, the authorized initialization command
was run:

```powershell
git init
```

```text
Initialized empty Git repository in C:/DEV/ProdGuardSQL/.git/
```

Immediately after initialization:

```powershell
git status --short --branch
```

```text
## No commits yet on master
?? IMPLEMENTATION_HANDOFF.md
?? PRODGUARD_SPEC_V2_FINAL.md
?? frontier-kit.zip
?? frontier-kit/
?? "micro1 - First Hackathon97ce7c5.pdf"
```

```powershell
git branch --show-current
```

```text
master
```

```powershell
git rev-parse HEAD
```

```text
HEAD
fatal: ambiguous argument 'HEAD': unknown revision or path not in the working tree.
Use '--' to separate paths from revisions, like this:
'git <command> [<revision>...] -- [<file>...]'
```

Exit code: `128`. The branch is `master`, the repository has no commits, and
there is no resolvable HEAD commit.

Final status after creating the two required records:

```powershell
git status --short --branch
```

```text
## No commits yet on master
?? IMPLEMENTATION_HANDOFF.md
?? PRODGUARD_SPEC_V2_FINAL.md
?? docs/
?? frontier-kit.zip
?? frontier-kit/
?? "micro1 - First Hackathon97ce7c5.pdf"
?? trajectories/
```

Exit code: `0`. All repository content remains untracked; no staging or commit
was requested or performed.

### Existing implementation and generated content

There is no ProdGuard-specific implementation:

- no `.sql` files;
- no ProdGuard/T-SQL/SQL Server detector, parser, state-diff, or sandbox code;
- no frozen ProdGuard cases, contracts, or labels.

The folder does, however, contain challenge-period imported generic runnable implementation
code in `frontier-kit/src`, `frontier-kit/evals`, and `frontier-kit/tests`, plus:

- a deterministic offline model stub;
- generic baseline and advanced agents;
- 11 placeholder evaluation cases using `success_rate` rather than ProdGuard's
  locked 12-case critical-defect F1 design;
- 97 generated trajectory files and generated baseline/advanced/comparison
  results from a prior Linux CPython 3.10.12 stub run;
- a pytest cache.

Those artifacts are scaffolding/examples, not current ProdGuard evidence. The
generated comparison also has an imported category-report mismatch: the
report reader expects `pass_rate`, while the summarizer emits
`primary_outcome`. No correction was made in this phase.

### Active, superseded, and supporting documents

| Document or artifact | Status |
| --- | --- |
| `PRODGUARD_SPEC_V2_FINAL.md` | **Active and primary.** Declares itself FINAL and approved for local preflight. |
| `IMPLEMENTATION_HANDOFF.md` | **Active but subordinate.** Explicitly names the final spec as governing. |
| `micro1 - First Hackathon97ce7c5.pdf` | **Active competition brief/rules**, subject to the local provenance limitation above. |
| `frontier-kit/README.md` and `frontier-kit/docs/*` | **Supporting challenge-period imported hackathon scaffolding/templates**, not a ProdGuard product specification. |
| `PRODGUARD_SPEC.md` (V1) | **Obsolete and absent.** Superseded by V2 FINAL. |
| `PRODGUARD_SPEC_V2.md` | **Obsolete and absent.** Superseded by V2 FINAL. |
| Generic 11-case task set, stub prompts, and generated results | **Placeholder/generated challenge-period scaffold output**, not the future frozen ProdGuard evaluation set or headline evidence. |

### Final specification versus handoff

No direct material normative contradiction was found. The handoff correctly
declares the final specification governing and follows its gate sequence. These
qualifications must remain visible:

1. Both documents say there is "no implementation code." Read literally, that
   is false because the folder has generic runnable frontier-kit code and
   generated outputs. The accurate interpretation is "no ProdGuard-specific
   implementation, detector, or frozen evaluation set." Handoff section 8
   partially supplies that qualifier by identifying the frontier-kit as
   imported scaffolding that predates ProdGuard implementation, not necessarily
   pre-competition material.
2. Handoff P2 and final-spec section 9.1 both require an actual authenticated
   API call before a runtime model is finalized. Phase 0A expressly prohibits
   that call, so P2 remains incomplete and model identity remains unverified.
3. The handoff's LocalDB fallback is conditional and expressly requires an
   amendment to the final reproduction design. It is not equivalent to the
   official SQL Server 2022 Docker evidence path and must never be substituted
   silently.
4. Independent-model review is a disclosed fallback for evaluation-label review
   only. It does not satisfy the PDF's separate qualified-human operational
   review/approval requirement for consequential action. The locked DBA or
   technical-lead final gate must remain a qualified human.
5. The frontier-kit's current 11-case `success_rate` documentation and stub
   output would conflict with the final spec's 12-case F1/evidence design if
   treated as current ProdGuard documentation. It is therefore classified as a
   placeholder to be replaced later, not as a governing contradiction.

## 2. Required Windows, Docker, and SQL Server command outputs

### `docker version`

Exact command:

```powershell
docker version
```

Complete output:

```text
Client:
 Version:           28.3.2
 API version:       1.51
 Go version:        go1.24.5
 Git commit:        578ccf6
 Built:             Wed Jul  9 16:12:31 2025
 OS/Arch:           windows/amd64
 Context:           desktop-linux
error during connect: Get "http://%2F%2F.%2Fpipe%2FdockerDesktopLinuxEngine/v1.51/version": open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified.
```

Exit code: `1`.

### `docker info --format "{{.ServerVersion}}"`

Exact command:

```powershell
docker info --format "{{.ServerVersion}}"
```

Complete output (the command emitted an initial blank line):

```text

error during connect: Get "http://%2F%2F.%2Fpipe%2FdockerDesktopLinuxEngine/v1.51/info": open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified.
```

Exit code: `1`.

### `docker context show`

Exact command:

```powershell
docker context show
```

Complete output:

```text
desktop-linux
```

Exit code: `0`.

### `docker ps`

Exact command:

```powershell
docker ps
```

Complete output:

```text
error during connect: Get "http://%2F%2F.%2Fpipe%2FdockerDesktopLinuxEngine/v1.51/containers/json": open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified.
```

Exit code: `1`.

### `sqllocaldb info`

Exact command:

```powershell
sqllocaldb info
```

Complete output:

```text
MSSQLLocalDB
<REDACTED_LOCALDB_INSTANCE>
```

Exit code: `0`.

### `wsl --status`

Exact command:

```powershell
wsl --status
```

Complete decoded textual output:

```text
Default Distribution: Ubuntu
Default Version: 2
```

Exit code: `0`.

### `wsl -l -v`

Exact command:

```powershell
wsl -l -v
```

Complete decoded textual output:

```text
  NAME              STATE           VERSION
* Ubuntu            Stopped         2
  docker-desktop    Stopped         2
```

Exit code: `0`.

## 3. Additional host feasibility evidence

### Docker and WSL

```powershell
docker --version
```

```text
Docker version 28.3.2, build 578ccf6
```

Exit code: `0`.

The installed Docker CLI is 28.3.2 and the active context is
`desktop-linux`. The daemon is **not** responding: the selected Docker Desktop
Linux-engine named pipe does not exist. A CLI installation alone is therefore
not counted as a pass.

```powershell
wsl --version
```

```text
WSL version: 2.5.10.0
Kernel version: 6.6.87.2-1
WSLg version: 1.0.66
MSRDC version: 1.2.6074
Direct3D version: 1.611.1-81528511
DXCore version: 10.0.26100.1-240331-1435.ge-release
Windows version: 10.0.26200.9278
```

Exit code: `0`. WSL2 is installed and available. Ubuntu and docker-desktop are
both version 2 and stopped. Nothing was started.

### RAM and Docker-image drive

The existing Docker data disk was found at the standard redacted location
`<USERPROFILE>\AppData\Local\Docker\wsl\disk\docker_data.vhdx`, so `C:` is the
drive that stores Docker image data on this machine.

Exact read-only capacity command:

```powershell
$cs = Get-CimInstance Win32_ComputerSystem
$disk = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'"
[pscustomobject]@{
  TotalPhysicalMemoryBytes = [uint64]$cs.TotalPhysicalMemory
  TotalPhysicalMemoryGiB = [math]::Round([double]$cs.TotalPhysicalMemory / 1GB, 2)
  DockerImageDrive = $disk.DeviceID
  DriveSizeBytes = [uint64]$disk.Size
  DriveFreeBytes = [uint64]$disk.FreeSpace
  DriveFreeGiB = [math]::Round([double]$disk.FreeSpace / 1GB, 2)
} | Format-List
```

Output:

```text
TotalPhysicalMemoryBytes : 67999420416
TotalPhysicalMemoryGiB   : 63.33
DockerImageDrive         : C:
DriveSizeBytes           : 999182823424
DriveFreeBytes           : 93105393664
DriveFreeGiB             : 86.71
```

### LocalDB

```powershell
sqllocaldb versions
```

```text
Microsoft SQL Server 2016 (13.0.7037.1)
Microsoft SQL Server 2019 (15.0.4382.1)
Microsoft SQL Server 2025 (17.0.4025.3)
```

Exit code: `0`.

Read-only `sqllocaldb info <instance>` checks found:

```text
INSTANCE: MSSQLLocalDB
Name:               mssqllocaldb
Version:            15.0.4382.1
Shared name:
Owner:              <REDACTED_WINDOWS_ACCOUNT>
Auto-create:        Yes
State:              Stopped
Last start time:    8/12/2026 4:04:14 PM
Instance pipe name:

INSTANCE: <REDACTED_LOCALDB_INSTANCE>
Name:               <REDACTED_LOCALDB_INSTANCE>
Version:            17.0.4025.3
Shared name:
Owner:              <REDACTED_WINDOWS_ACCOUNT>
Auto-create:        No
State:              Stopped
Last start time:    8/13/2026 10:13:11 PM
Instance pipe name:
```

Both instance-detail commands exited `0`. `MSSQLLocalDB` is a viable
development fallback candidate, but no instance was started and no connectivity
or feature-parity test was performed because SQL execution is prohibited in
Phase 0A. LocalDB is not accepted here as official SQL Server 2022 container
evidence. Using it for published evidence would require an explicit amendment
and disclosure of weaker judge reproducibility. SQLite is not an acceptable
substitute.

### Other SQL Server installations and TCP port 1433

A sanitized read-only service and registry inventory produced:

```text
Instance  : <REDACTED_NAMED_INSTANCE>
State     : Running
StartMode : Auto

Instance  : DEFAULT
State     : Running
StartMode : Auto

ENGINE_SERVICE_COUNT=2

MajorFamily Version     PatchLevel
----------- -------     ----------
MSSQL16     16.0.1000.6 16.0.1190.2
```

This is evidence that a default and a named SQL Server 2022 Database Engine
installation appear available. They are not authorized ProdGuard sandboxes and
were not contacted. They may contain private or employer data and remain out of
scope unless a later instruction explicitly identifies an isolated, disposable
instance.

Exact port check:

```powershell
$listeners = @(Get-NetTCPConnection -LocalPort 1433 -State Listen -ErrorAction SilentlyContinue)
if ($listeners.Count -eq 0) { 'NO TCP LISTENER ON LOCAL PORT 1433' } else { $listeners | Select-Object LocalAddress,LocalPort,State,OwningProcess }
```

Output:

```text
NO TCP LISTENER ON LOCAL PORT 1433
```

### Docker verdict

**Docker: BLOCKED.** The CLI exists, but the daemon does not respond. No Docker
server version is available. The stopped docker-desktop WSL2 distribution and
missing engine named pipe are consistent with Docker Desktop not running.

### SQL Server sandbox verdict and image feasibility

**Official SQL Server sandbox feasibility: BLOCKED.** Because the Docker daemon
is unhealthy, the conditional image-feasibility step was not entered:

- availability of `mcr.microsoft.com/mssql/server:2022-latest` was not checked;
- pull approval was not requested because there was no healthy daemon against
  which an approved pull could run;
- the image was not pulled;
- no digest is available;
- no SQL Server container was started;
- no SA password or other credential was created or exposed.

When the daemon is healthy, the next checkpoint is to verify image availability,
then obtain explicit human approval before pulling, and record the resolved
digest without starting a container.

## 4. API and model preflight

Exact presence-only command (the value of each variable is neither dereferenced
nor printed):

```powershell
@('ANTHROPIC_API_KEY','OPENAI_API_KEY') | ForEach-Object {
  [pscustomobject]@{VariableName=$_; Present=[bool](Test-Path -LiteralPath "Env:$_")}
} | Format-Table -AutoSize
```

Output:

```text
VariableName      Present
------------      -------
ANTHROPIC_API_KEY   False
OPENAI_API_KEY       True
```

- `ANTHROPIC_API_KEY`: **ABSENT**.
- `OPENAI_API_KEY`: **PRESENT** in the current environment.
- No key value was read, printed, logged, or persisted.
- Runtime provider access, model identity, dated snapshot, entitlement, quota,
  billing status, and available credits are **UNVERIFIED**.
- Presence of an environment variable is not proof that it is valid or funded.
- ChatGPT, Codex, Claude Chat, or Claude Code subscription access is not treated
  as API access.

A later model preflight requires explicit approval for an authenticated API
call, selection of the intended provider and exact dated model, and confirmation
that the API account's billing/credits/quota cover the planned calls and
development reruns. No paid authenticated call was made in Phase 0A.

## 5. Reviewer preflight

**Evaluation-set reviewer: UNRESOLVED.**

No second human reviewer is claimed. The planned fallback is a clearly
disclosed independent-model review using Claude Code after Codex drafts the
cases and before the final frozen commit. That substitution must be described as
weaker than a qualified second-human label review. It is not authorized in this
phase, and it does not replace the qualified-human operational approval gate for
consequential SQL execution.

## 6. Risks, blockers, and next actions

1. **Docker daemon unavailable.** A human must start/repair Docker Desktop, then
   rerun all required Docker probes. Phase 0A did not change daemon state.
2. **SQL Server 2022 image and digest unverified.** After Docker is healthy,
   verify availability and request explicit approval before any pull.
3. **Official execution evidence unavailable.** LocalDB is only a development
   fallback candidate. Using it in place of Docker requires an explicit spec and
   reproduction-guide amendment; SQLite must not be substituted.
4. **Existing SQL Server services are unsafe as an assumed sandbox.** They were
   not connected to and remain out of scope pending explicit isolation and data
   ownership confirmation.
5. **Model identity and API access unverified.** The OpenAI variable name is
   present, but an authenticated check, model snapshot, billing, entitlement,
   quota, and price evidence remain pending explicit approval.
6. **Reviewer unresolved.** No second human reviewer exists in evidence. The
   independent-model fallback must be disclosed accurately if used later.
7. **Repository has no commit.** Git exists on `master`, but HEAD is unborn and
   every project artifact is untracked. No commit was requested or created.
8. **Imported generic results can be mistaken for ProdGuard evidence.** The
   11 placeholder cases, stub metrics, and prior trajectories must not be cited
   as the frozen 12-case result.
9. **PDF render cleanup limitation.** Visual inspection produced 10 page PNGs in
   a task-specific operating-system temporary directory outside the repository.
   Two exact-target cleanup attempts were rejected by execution policy; the
   temporary files contain only rendered pages from the governing PDF and no
   credentials. The private absolute path is intentionally not recorded here.

## 7. Phase result

Docker is blocked, so the official SQL Server sandbox and image digest cannot be
verified. Runtime model identity and reviewer identity are also unresolved.
Implementation and evaluation-set creation remain prohibited.

**BLOCKED**

---

# Phase 0E current-state update - independent model verification, SQL authentication diagnosis, and draft corpus

**Recorded:** 2026-08-30 12:16 America/New_York

This section supersedes the current-status conclusions in Phases 0A-0D while
preserving their earlier command outputs as historical evidence. Phase 0E
explicitly makes the model gate, SQL authentication gate, and proposed-corpus
drafting status independent.

## 28. Current status

| Gate or artifact | Current status | Evidence boundary |
| --- | --- | --- |
| MODEL_PREFLIGHT | **PASS** | One authorized request returned HTTP 200 and `response.model=gpt-5.6-terra` |
| SQL_AUTH_DIAGNOSIS | **BLOCKED** | The sole authorized diagnostic reached readiness but `sa` authentication failed |
| CORPUS_DRAFT | **READY** | Twelve-case structure and metadata validate; no submitted case SQL was executed |
| DETECTOR_IMPLEMENTATION | **NOT STARTED** | No parser, rule, detector, runner, agent, executor, verifier, report, or UI was implemented |
| FROZEN_CORPUS | **NOT CREATED** | `evals/frozen/` is absent |
| CLAUDE_CODE_REVIEW | **PENDING** | Reviewer remains `UNRESOLVED`; the disclosed independent-model fallback has not run |

SQL authentication remains blocked, but that result does not invalidate the
successful model verification or prevent a proposed corpus from being prepared
for independent review under `evals/draft/`. It still prevents execution-backed
label confirmation, freezing, final evaluation, and implementation.

## 29. OpenAI model verification

The human attested that the API organization had a $10.00 prepaid balance,
auto-reload was off, a new restricted project-scoped key had Models Read and
Responses Write permissions, all other permissions were None, and Codex plus
parent terminals had restarted. These billing, key-scope, and permission facts
were not independently inspected through a provider billing or administration
endpoint.

A presence-only check established that `OPENAI_API_KEY` existed and was
non-empty without displaying, inspecting, hashing, logging, or persisting its
value. Exactly one authenticated request was then made before the Phase 0E SQL
diagnostic. No preliminary request, model-list request, retry, repair prompt,
tool call, web search, file search, or alternate-model request was made.

Exact non-sensitive request shape:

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
            "properties": {"status": {"type": "string", "enum": ["ok"]}},
            "required": ["status"],
            "additionalProperties": False,
        },
    }},
)
~~~

Sanitized provider result:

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
temperature=omitted
store=false
tools=[]
~~~

The strict response body conformed to the one-field status schema. The measured
42 input and 15 output tokens correspond arithmetically to $0.000264 at the
official standard short-context rates retrieved on 2026-08-30. Provider billing
records remain authoritative. The successful request verifies current access to
the requested alias; because the provider exposes no dated Terra snapshot, it
does not guarantee an immutable future backend.

Amendment 001 is finalized with the verified identifier and disclosed snapshot
limitation. Amendment 002 locks identical baseline and ProdGuard runtime
parameters. No baseline or ProdGuard evaluation call was made.

## 30. SQL Server diagnostic

The only authorized SQL Server attempt used the pinned image:

~~~text
mcr.microsoft.com/mssql/server@sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89
~~~

The controlling PowerShell child generated a 36-character credential from the
literal prefix `Pg!7` and 32 cryptographically random lowercase hexadecimal
characters. The value and any reversible derivative were not output or retained
in a transcript, file, hash, or repository artifact. Docker's temporary storage
of the value in disposable container configuration until removal is explicitly
acknowledged. The Docker Env array was never inspected.

Sanitized container command shape:

~~~text
docker run --detach --name <UNIQUE_PHASE0E_GUID_NAME> --pull never
  --restart no --network none --label com.prodguard.phase=0e
  --env ACCEPT_EULA=Y --env MSSQL_PID=Developer --env MSSQL_SA_PASSWORD
  mcr.microsoft.com/mssql/server@sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89
~~~

The container had no published port, mount, persistent volume, or Docker
network attachment, and used restart policy `no`. Every Docker inspection was
field-scoped to network mode, port-binding count, mount count, restart policy,
running state, or exit code. Readiness came from logs, not an extra SQL query.

Inside the same container, its own `MSSQL_SA_PASSWORD` was checked only for
presence and length, exported as `SQLCMDPASSWORD`, and used by:

~~~bash
/opt/mssql-tools18/bin/sqlcmd \
  -S tcp:127.0.0.1,1433 \
  -U sa \
  -C -b -l 15 -t 30 -r1 \
  -Q "SELECT 1 AS SmokeResult; SELECT @@VERSION AS SqlServerVersion;"
~~~

Exactly those two authorized SELECT statements were submitted as one batch.
No native SQL Server or LocalDB instance was contacted. Sanitized result:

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

The relevant setup log said `Password policy update was successful.` The
corresponding Error 18456 entry gave the exact reason `An error occurred while
evaluating the password.` This is classified from the reason text as password
evaluation failure, not inferred from State 7. The evidence does not establish
the deeper SQL Server root cause.

The container was removed immediately. Fresh checks showed zero matching
containers, zero ProdGuard volumes, zero ProdGuard networks, and both temporary
host credential-variable names absent. No password reset, second container,
native SQL instance, or LocalDB fallback followed.

## 31. Draft corpus and non-executing validation

Amendment 003 records that draft authoring no longer depends on complete SQL
preflight, while independent review, SQL execution validation, freeze-before-
detector integrity, qualified-human execution approval, reproducibility, and
credential protections remain mandatory.

The proposed corpus contains exactly one draft case for each locked taxonomy
cell C1, C2, A1-A3, B1-B6, and D1. It includes twelve submitted T-SQL files,
twelve deployment contracts, twelve deterministic seed fixtures, twelve
provisional ground-truth files, one shared synthetic schema, a machine-readable
manifest, three JSON Schemas, authoring notes, a README, and a structural
validator. Every ground-truth file is `DRAFT_UNREVIEWED`; every state-dependent
label is `PENDING`; reviewer identity is `UNRESOLVED`.

The validation command is metadata-only and treats SQL files as opaque text:

~~~powershell
& .\evals\draft\validation\validate_draft.ps1
~~~

Retained result:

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

This PASS means only file, schema, taxonomy-mapping, line-range, and selected
cross-file invariants are structurally valid. It is not SQL Server execution
evidence. No submitted SQL script was executed and no runtime correctness is
claimed.

## 32. Reviewer, risks, and next actions

The evaluation-set reviewer remains **UNRESOLVED**. The planned fallback is a
clearly disclosed independent-model review using Claude Code. It has not yet
occurred, is not a second-human review, and is weaker than review by an
independent qualified human.

Remaining risks and required next actions:

1. Diagnose the SQL Server password-evaluation failure under a new, explicitly
   authorized phase; do not repeat Phase 0E's exhausted container attempt.
2. Have Claude Code review all twelve provisional scripts, contracts, fixtures,
   and labels without running a baseline or implementing a detector.
3. Resolve accepted review findings, then obtain qualified-human approval for
   disposable SQL execution and validate all execution-dependent behavior.
4. Do not create `evals/frozen/` until review and SQL evidence are complete.
5. Do not implement any ProdGuard component until the reviewed, validated
   corpus has been frozen in a final Git commit.

Phase 0E authoring creates 59 files: 56 under `evals/draft/`, Amendments 002 and
003, and the Phase 0E trajectory. It modifies Amendment 001 and this preflight
record. The planned commit subject is exactly
`test(eval): draft predeclared ProdGuard corpus for independent review`; its
hash must be reported externally after creation because a commit cannot contain
its own hash.

**READY FOR CLAUDE CODE DRAFT LABEL REVIEW**


---

# Phase 0B - recovered infrastructure, provenance, and model preflight

**Phase 0B activity date:** 2026-08-29 (America/New_York)
**Docker/API capture:** 2026-08-29 16:44:55 through 16:54:15 -04:00
**Initial provenance commit at Phase 0B capture (superseded in Phase 0C):**
`3919fff40e62a3ffee5070abcd0ba1846f1b8048`
**Branch:** `main`
**Phase 0B result:** **BLOCKED**

Phase 0B recovered Docker and verified the official image pull path. The single
approved smoke container started and reached SQL Server readiness, but the
allowed validation query could not connect while the container was configured
with `--network none`; the container was then removed. The single
approved OpenAI request reached the provider but failed with exhausted API
credits before a model response was created. No second container or second API
request was attempted.

## 8. Phase 0B status summary

| Gate | Status | Evidence |
| --- | --- | --- |
| Repository provenance boundary | PASS | Initial commit created on `main`; generic caches/results/trajectories removed |
| Docker daemon | PASS | Client and server 28.3.2; server calls succeed |
| WSL2/Docker Desktop backend | PASS | Ubuntu and docker-desktop both WSL2 and running |
| Official SQL Server image pull | PASS | Digest `sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89` |
| SQL Server Docker sandbox feasibility | **BLOCKED** | Image/start/readiness/removal passed, but runtime SELECT evidence and the strict credential-handling condition did not |
| Smoke container lifecycle | PASS | Started, reached readiness, removed, and verified absent |
| Smoke credential handling | **BLOCKED** | The value was not printed or written to a project file, but Docker stored the inherited environment value in inspectable container configuration until removal; this did not meet the strict in-memory-only condition |
| SQL validation statements | **BLOCKED** | `sqlcmd` connection to `localhost` timed out under `--network none`; no result rows or `@@VERSION` output |
| OpenAI provider request | **BLOCKED** | HTTP 429 `credit_balance_exhausted`; no response model or usage |
| Runtime model lock | **BLOCKED** | Candidate retained, but access and returned model are unverified |
| Evaluation-label reviewer plan | SET; REVIEW PENDING | Independent-model substitution using Claude Code; not a human review |

## 9. Repository boundary and provenance commit

Required initial commands:

```powershell
git status --short --branch
git branch --show-current
git rev-parse HEAD
```

Complete outputs before the first commit:

```text
## No commits yet on master
?? IMPLEMENTATION_HANDOFF.md
?? PRODGUARD_SPEC_V2_FINAL.md
?? docs/
?? frontier-kit.zip
?? frontier-kit/
?? "micro1 - First Hackathon97ce7c5.pdf"
?? trajectories/

master

HEAD
fatal: ambiguous argument 'HEAD': unknown revision or path not in the working tree.
Use '--' to separate paths from revisions, like this:
'git <command> [<revision>...] -- [<file>...]'
```

The HEAD check exited `128`; the status and branch checks exited `0`.

Actions completed:

- created the root `.gitignore` with environment, secret, Python cache, virtual
  environment, build, log, result, and trajectory exclusions;
- retained `frontier-kit.zip` unchanged;
- created `docs/PROVENANCE.md` with the ZIP/PDF hashes, observed import dates,
  and challenge-period classification;
- removed exactly 103 generated/cache files from the extracted kit: 3 pytest
  cache files, 3 stub result files, and 97 sample JSONL trajectories;
- removed the two cache directories and preserved both artifact `.gitkeep`
  files plus all 37 source/template files;
- renamed the unborn branch from `master` to `main`;
- created the requested first commit.

```text
commit=3919fff40e62a3ffee5070abcd0ba1846f1b8048
subject=chore: record challenge-period scaffold and Phase 0A preflight
author-date=2026-08-29T16:44:42-04:00
committer-date=2026-08-29T16:44:42-04:00
```

All 37 retained extracted frontier-kit files were independently matched to
their source-ZIP entries before the one explicit provenance banner change in
`frontier-kit/docs/PRIOR_ART.md`. No generated cache, result, or sample
trajectory is tracked.

## 10. Docker and WSL recovery

### `docker version`

```powershell
docker version
```

```text
Client:
 Version:           28.3.2
 API version:       1.51
 Go version:        go1.24.5
 Git commit:        578ccf6
 Built:             Wed Jul  9 16:12:31 2025
 OS/Arch:           windows/amd64
 Context:           desktop-linux

Server: Docker Desktop 4.44.3 (202357)
 Engine:
  Version:          28.3.2
  API version:      1.51 (minimum version 1.24)
  Go version:       go1.24.5
  Git commit:       e77ff99
  Built:            Wed Jul  9 16:13:55 2025
  OS/Arch:          linux/amd64
  Experimental:     false
 containerd:
  Version:          1.7.27
  GitCommit:        05044ec0a9a75232cad458027ca83437aae3f4da
 runc:
  Version:          1.2.5
  GitCommit:        v1.2.5-0-g59923ef
 docker-init:
  Version:          0.19.0
  GitCommit:        de40ad0
```

Exit code: `0`.

### `docker info --format "{{.ServerVersion}}"`

```powershell
docker info --format "{{.ServerVersion}}"
```

```text
28.3.2
```

Exit code: `0`.

### `docker context show`

```powershell
docker context show
```

```text
desktop-linux
```

Exit code: `0`.

### `docker ps`

```powershell
docker ps
```

```text
CONTAINER ID   IMAGE     COMMAND   CREATED   STATUS    PORTS     NAMES
```

Exit code: `0`.

### `wsl --status`

The complete UTF-16 console text is decoded without omission:

```powershell
wsl --status
```

```text
Default Distribution: Ubuntu
Default Version: 2
```

Exit code: `0`.

### `wsl -l -v`

The complete UTF-16 console text is decoded without omission:

```powershell
wsl -l -v
```

```text
  NAME              STATE           VERSION
* Ubuntu            Running         2
  docker-desktop    Running         2
```

Exit code: `0`.

Docker therefore passes Phase 0B: both client and server information returned
successfully.

## 11. SQL Server 2022 image and smoke container

Approved pull command:

```powershell
docker pull mcr.microsoft.com/mssql/server:2022-latest
```

Complete output:

```text
2022-latest: Pulling from mssql/server
97b84b17711a: Pulling fs layer
cb5e374be662: Pulling fs layer
5c0f317cd3b8: Pulling fs layer
cb5e374be662: Download complete
cb5e374be662: Pull complete
97b84b17711a: Download complete
5c0f317cd3b8: Download complete
5c0f317cd3b8: Pull complete
97b84b17711a: Pull complete
Digest: sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89
Status: Downloaded newer image for mcr.microsoft.com/mssql/server:2022-latest
mcr.microsoft.com/mssql/server:2022-latest
```

Exit code: `0`. Pull completion status: **PASS**.

Resolved metadata:

```text
Repository digest: mcr.microsoft.com/mssql/server@sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89
Image ID: sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89
Created: 2026-07-08T06:44:23.764648349Z
OS/architecture: linux/amd64
Image-inspect content size: 624874967 bytes (0.582 GiB)
Docker local unpacked size: 2.34 GB
Docker local unique size: 2.339 GB
Image label product: Microsoft SQL Server
Image label version: 16.0.4265.3
```

The Docker backend reports both content-store and unpacked/unique size metrics;
both are retained rather than presenting one as the other.

### Smoke lifecycle and security

- Container name: `prodguard-sqlserver-smoke-phase0b`.
- Image was referenced by the resolved digest.
- Password: generated with a cryptographic RNG in process memory, guaranteed to
  contain upper/lower/digit/special categories, never printed, and removed from
  the PowerShell process environment after use.
- The value was passed to Docker through inherited `MSSQL_SA_PASSWORD`
  environment metadata, as required by this image. Docker container environment
  values are inspectable in the container configuration while the container
  exists. This was transient persistence outside the generating process and did
  **not** satisfy the instruction's strict in-memory-only/no-persistence
  condition.
- No password file, `.env`, source file, Markdown value, or Git artifact was
  created.
- No host port was published.
- Container network was set to `none`.
- `MSSQL_PID=Developer`; no native SQL Server or LocalDB instance was contacted.
- No volume was attached and no user database or fixture was created.

Sanitized execution output:

```text
SMOKE_CONTAINER_STARTED=PASS
HOST_PORTS_PUBLISHED=NONE
CONTAINER_NETWORK=none
SQL_READY=PASS (log poll 5)
SQLCMD_PATH=/opt/mssql-tools18/bin/sqlcmd
SQL validation failed: Sqlcmd: Error: Microsoft ODBC Driver 18 for SQL Server : Login timeout expired. Sqlcmd: Error: Microsoft ODBC Driver 18 for SQL Server : TCP Provider: Error code 0x2AFA. Sqlcmd: Error: Microsoft ODBC Driver 18 for SQL Server : A network-related or instance-specific error has occurred while establishing a connection to localhost. Server is not found or not accessible. Check if instance name is correct and if SQL Server is configured to allow remote connections. For more information see SQL Server Books Online..
SMOKE_CONTAINER_REMOVE_EXIT=0
SMOKE_CONTAINER_REMOVED=PASS
```

Independent post-cleanup verification:

```text
SMOKE_CONTAINER_MATCH_COUNT=0
SMOKE_CONTAINER_ABSENT=PASS
```

The container reached SQL Server's readiness log, but `sqlcmd` could not
resolve/connect to the hostname `localhost` in the container configured with
`--network none`. This run does not prove that the network mode itself caused
the failure; the observed error is consistent with hostname-resolution failure,
and no authorized second container was available to isolate the cause. The only
submitted query text was exactly `SELECT 1; SELECT @@VERSION;`; it did not
connect, so neither statement produced a result and no SQL state changed.
Runtime `@@VERSION`/edition evidence is therefore **BLOCKED**. The image label
records SQL Server version 16.0.4265.3 and the container requested Developer
edition, but those facts do not replace the failed runtime query.

The approval covered one smoke container. No second container was started after
the first was removed. Its current Docker configuration no longer exists, but
no claim is made about lower-level Docker storage remnants.

## 12. OpenAI API, model identity, pricing, and budget

Presence-only result:

```text
VariableName   Present
------------   -------
OPENAI_API_KEY    True
```

The value was never printed, echoed, logged, or persisted.

The machine-wide SDK was 1.108.1. A no-change package resolution identified
OpenAI Python SDK 3.6.0 as the current release. Version 3.6.0 was installed into
the ignored repository `.venv` and used for the approved smoke request, leaving
the machine-wide installation unchanged.

Request configuration:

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

The prompt was neutral and contained no project or private content. No web
search, file search, or other tool was supplied.

Complete sanitized API result:

```json
{
  "error_type": "RateLimitError",
  "http_status": 429,
  "message": "Error code: 429 - {'error': {'message': 'You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.', 'type': 'insufficient_quota', 'param': None, 'code': 'credit_balance_exhausted'}}",
  "requested_model": "gpt-5.6-terra",
  "sdk_version": "3.6.0",
  "success": false,
  "x_request_id": "req_0458d75875fd419ebc90720564a587d6"
}
```

- HTTP status: `429`.
- Requested model: `gpt-5.6-terra`.
- `response.model`: unavailable; no model response was created.
- Provider token usage: unavailable; no billable model output was returned.
- Safely captured account rate-limit headers: unavailable from the sanitized
  failure record.
- Exact blocker: API credit balance exhausted.

This was a billing/quota failure, not a model-not-found response. No model list
request and no silent alternative-model selection was made. Restoring credits
or billing is the required next human action before a new approved smoke call.

### Model identifier amendment

The official
[`gpt-5.6-terra` model page](https://developers.openai.com/api/docs/models/gpt-5.6-terra),
retrieved 2026-08-29, supports Responses, Structured Outputs, and reasoning
efforts including medium, but exposes no distinct dated snapshot suffix.
`docs/AMENDMENT_001_MODEL_ID.md` records the alternative reproducibility method
without fabricating a dated model ID. It remains provisional because the API
did not return `response.model`.

Candidate configuration retained for identical baseline and ProdGuard-agent use
after successful access verification:

```yaml
model: gpt-5.6-terra
reasoning_effort: medium
temperature: omitted
max_output_tokens: 1200
transport_retries: 1
semantic_retries: 0
evaluation_runs: 3
```

This configuration is **proposed but not locked**.

### Official rates and estimate

Official sources retrieved 2026-08-29:

- [GPT-5.6 Terra model page](https://developers.openai.com/api/docs/models/gpt-5.6-terra)
- [OpenAI API pricing](https://developers.openai.com/api/docs/pricing)

Standard short-context text-token rates:

| Token category | Rate per 1M tokens |
| --- | ---: |
| Uncached input | $2.00 |
| Cached input | $0.20 |
| Cache write | $2.50 |
| Output, including reasoning | $12.00 |

Budget assumptions:

- 4,000 uncached input tokens per call;
- the full 1,200 output-token cap per call, including reasoning tokens;
- Standard short-context processing;
- no tools, regional uplift, Fast mode, Batch/Flex pricing, or guaranteed cache
  discount;
- retries excluded from the base calculation and covered by the development
  allowance.

```text
Per call:
  (4,000 / 1,000,000 * $2.00) + (1,200 / 1,000,000 * $12.00)
  = $0.0224

One 72-call evaluation run:
  288,000 input tokens = $0.5760
   86,400 output tokens = $1.0368
  total = $1.6128 (~$1.61)

Three complete evaluation runs (216 calls):
  864,000 input tokens = $1.7280
  259,200 output tokens = $3.1104
  total = $4.8384 (~$4.84)

Development allowance:
  one additional 72-call-run equivalent = $1.6128 (~$1.61)

Three runs plus development allowance:
  $6.4512 (~$6.45)
```

These are planning estimates, not measured cost. Actual billing must use
provider-reported usage and then-current prices and may differ because of
retries, cache writes/hits, service tier, region, or price changes.

## 13. Evaluation-label reviewer plan

**INDEPENDENT-MODEL REVIEW SUBSTITUTION — CLAUDE CODE**

- Claude Code will review all twelve draft cases and labels read-only.
- Claude Code did not author those cases.
- This is not a second-human review.
- It is weaker than independent qualified-human review.
- It does not replace the qualified human approval gate before consequential
  SQL execution.
- The actual review remains pending until the twelve cases are drafted.

No case or label was created during Phase 0B.

## 14. Phase 0B blockers and stop state

1. The single approved SQL smoke container was exhausted by the failed
   `localhost` connection attempt. Another container requires a new explicit
   approval before the two allowed SELECT statements can be revalidated.
2. Passing the password through Docker's required container environment made it
   inspectable in transient container configuration until removal, so the
   strict in-memory-only/no-persistence approval condition was not met.
3. OpenAI billing/credits are exhausted. A successful authenticated call and
   returned model identity remain unavailable.
4. The candidate model is not locked, and `response.model`/token usage/rate-limit
   metadata are absent.
5. The independent-model label review is planned but cannot occur until cases
   exist; case drafting remains outside this phase.

No ProdGuard detector, parser, deterministic rule, baseline runner, analysis
agent, sandbox executor, verifier, report generator, or UI exists. No ProdGuard
evaluation case, contract, fixture, or label exists.

**BLOCKED**


---

# Phase 0C - Phase 0B blocker-resolution attempt

**Captured:** 2026-08-29 17:15 through 18:04 -04:00
**Branch:** `main`
**Phase 0C result:** **BLOCKED**

Phase 0C successfully sanitized reachable local Git history. The one approved
SQL Server container then reached readiness, and the numeric-loopback endpoint
returned a SQL Server authentication response, but login failed. Neither
authorized SELECT returned. The container was removed and verified absent.
Because the numeric TCP endpoint itself returned a SQL Server authentication
response, the condition "if `tcp:127.0.0.1,1433` fails" was interpreted as an
endpoint-transport failure rather than an authentication failure. On that
disclosed interpretation, the one approved additional OpenAI request was made
without retries and returned HTTP 429 `insufficient_quota`. SQL runtime proof
and runtime-model verification therefore both remain blocked.

## 15. Phase 0C status summary

| Gate | Status | Evidence |
| --- | --- | --- |
| Conditional Git-history sanitization | PASS | No remote/tracking/push evidence; exactly five label occurrences were removed from ref- and reflog-reachable history |
| Docker daemon and pinned image | PASS | Client/server 28.3.2; pinned image ID equals the approved digest |
| Container isolation/lifecycle | PASS | Network `none`, zero published host ports, zero mounts, removed and absent |
| Credential cleanup proof | **BLOCKED** | In-child environment-provider checks remained false; fresh-process absence proves no persistence after child exit only |
| SQL Server readiness | PASS | Readiness log observed after 14.686 seconds at poll 7 |
| SQL runtime SELECT proof | **BLOCKED** | `sqlcmd` exit 1: login failed for `sa`; neither SELECT returned |
| OpenAI Phase 0C request | **BLOCKED** | Exactly one no-retry request returned HTTP 429 `insufficient_quota` |
| Runtime model lock | **BLOCKED** | No model response or usage record; candidate remains provisional |
| Specification parameter amendment | NOT CREATED | No verified configuration exists to reconcile truthfully |
| Reviewer | PENDING | Independent-model substitution remains pending draft corpus |

## 16. Conditional Git-history sanitization

Required precondition commands and outputs:

```powershell
git status --short --branch
git remote -v
git branch -r
git log --oneline --decorate --all
```

```text
## main

[no remotes]

[no remote-tracking branches]

0f3540e (HEAD -> main) chore: verify SQL Server sandbox and runtime model preflight
3919fff chore: record challenge-period scaffold and Phase 0A preflight
```

Additional read-only evidence found no remote configuration, upstream, push
configuration, remote refs/logs, tags, stash, push reflog action, or Git
operation in progress. Both commits were unsigned. This establishes no
repository evidence of a push or Git share; it cannot disprove out-of-band
copying or an external repository that is not configured here.

The machine-specific label value is intentionally not repeated. It occurred
exactly five times, all in the root commit and only in:

```text
docs/PREFLIGHT.md                         3 occurrences
trajectories/build/PHASE_0A_CODEX.md      2 occurrences
```

The rewrite used a detached temporary worktree inside the workspace. Only the
five occurrences were replaced with `<REDACTED_LOCALDB_INSTANCE>`. Pre-commit
diff evidence was:

```text
3  3  docs/PREFLIGHT.md
2  2  trajectories/build/PHASE_0A_CODEX.md
```

The initial commit was amended with its exact original author, committer,
dates, and message. Phase 0B was rebuilt with `git commit-tree`, the new initial
parent, its exact original metadata/message, and its exact original tree. The
branch update used an old-value-guarded `git update-ref`. No backup branch, tag,
`refs/original`, replace ref, rewritten ref, remote ref, force-push, garbage
collection, or prune operation was created or run.

Current replacement hashes:

| Role | Superseded hash | Current valid hash |
| --- | --- | --- |
| Initial provenance commit | `3919fff40e62a3ffee5070abcd0ba1846f1b8048` | `d23556ec82eb0dae8cfa8c76fcde486ea7fcc6a9` |
| Phase 0B commit | `0f3540ee404ebecc3d2eb15c3ea60e3292908982` | `9456f2bff1b90a93a48db876cec6a520e8495eb6` |

Immediate post-rewrite, pre-Phase-0C-documentation-commit snapshot:

```text
ref_and_reflog_reachable_commit_count=2
reachable_commits_with_label=0
codex_tree_ref_label_hits=0
backup_or_remote_ref_count=0
garbage_collection_run=False
working_tree_clean=True
9456f2b (HEAD -> main) chore: verify SQL Server sandbox and runtime model preflight
d23556e chore: record challenge-period scaffold and Phase 0A preflight
```

Because destructive garbage collection was prohibited, superseded objects
remain locally as unreachable Git objects and may be forensically recoverable
until a future eligible prune/garbage-collection operation occurs. The verified
claim is that the label is absent from ref- and reflog-reachable history, not
that the old bytes were physically erased.

## 17. SQL Server runtime-proof attempt

The revised password decision was attempted under the approved constraints. A
new strong random password was generated in one child PowerShell process and
the bare inherited `MSSQL_SA_PASSWORD` name was passed to Docker. The literal
value was never printed or placed in a project file or command argument and was
acknowledged as transiently inspectable in container metadata. The
`SQLCMDPASSWORD` name was also passed bare to `docker exec`, but the failed
login means successful value delivery/equivalence was not proven. No native SQL
Server, LocalDB, employer, client, or production credential/data source was
used.

An initial read-only image-inspection template failed before `docker run`:

```text
template parsing error: template: :1:7: executing "" at <.RepoDigests>:
wrong type for value; expected []string; got []interface {}
```

No container had been created, so the single-container approval was still
unused. The corrected read-only check compared `docker image inspect --format
'{{.Id}}'` with the approved digest. It passed.

Sanitized output from the one approved container:

```text
DOCKER_DAEMON=PASS
DOCKER_VERSION=client=28.3.2 server=28.3.2
DOCKER_SERVER_VERSION=28.3.2
DOCKER_CONTEXT=desktop-linux
IMAGE_REFERENCE=mcr.microsoft.com/mssql/server@sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89
IMAGE_ID=sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89
IMAGE_DIGEST_VERIFIED=PASS
SMOKE_CONTAINER_NAME=prodguard-sqlserver-smoke-phase0c-a2a055799c884e5daca663665508bee2
SMOKE_CONTAINER_ID=<REDACTED_EPHEMERAL_CONTAINER_ID>
PASSWORD_VALUE_OUTPUT=NO
PASSWORD_DOCKER_METADATA_VISIBILITY=TRANSIENTLY_INSPECTABLE_UNTIL_REMOVAL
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
SQL_SMOKE_FAILURE_BEGIN
Both SELECT results were not proven.
SQL_SMOKE_FAILURE_END
MSSQL_SA_PASSWORD_HOST_ENV_CLEARED=False
SQLCMDPASSWORD_HOST_ENV_CLEARED=False
SMOKE_CONTAINER_REMOVE_EXIT=0
SMOKE_CONTAINER_REMAINING_COUNT=0
SMOKE_CONTAINER_ABSENT=True
SQL_SMOKE_OVERALL=False
```

The two `...HOST_ENV_CLEARED=False` lines are retained rather than hidden. The
finally block requested removal through the .NET process-environment API, but
PowerShell's environment provider still reported entries inside that child
process. The child process then exited. A new process independently verified:

```text
MSSQL_SA_PASSWORD_present=False
SQLCMDPASSWORD_present=False
phase0c_container_match_count=0
```

The password value never appeared in captured output. The only query text
submitted to `sqlcmd` was exactly:

```sql
SELECT 1 AS SmokeResult;
SELECT @@VERSION AS SqlServerVersion;
```

The numeric endpoint reached SQL Server sufficiently to receive an
authentication rejection, but the login did not succeed. Neither statement
executed, `SmokeResult` is unavailable, and runtime SQL Server version/edition
is unavailable. No cause was isolated after the failure because the approval
allowed exactly one container. The container was removed immediately and
verified absent.

## 18. OpenAI model verification and cost state

The numeric-loopback endpoint reached SQL Server and returned an authentication
rejection. I interpreted the explicit condition "if
`tcp:127.0.0.1,1433` fails" as an endpoint-transport failure, not a later
authentication failure. This interpretation is disclosed because the wording
is procedurally ambiguous; it does not change the blocked SQL result. Exactly
one additional OpenAI Responses API request was then made with transport
retries disabled. The sanitized result was:

```text
OPENAI_API_KEY_present=True
Timestamp UTC: 2026-08-29T21:48:59.405978+00:00
HTTP status: 429
x-request-id: req_c8e97af31f7a438398918ea7effc98f2
SDK exception type: RateLimitError
Provider error type: insufficient_quota
Provider error code: credit_balance_exhausted
Requested model: gpt-5.6-terra
response.model: not available
OpenAI Python SDK: 3.6.0
Reasoning effort: none
Temperature: omitted
Maximum output tokens: 100
Transport retries: 0
Tools: none
Store: false
Structured output: strict JSON Schema
Input tokens: not available
Output tokens: not available
Reasoning tokens: not available
Safe rate-limit metadata: not available
prompt_sha256: 81a5e98cd1a2a3930a543fbb29f44503864be5133430459c8fe92e539192a870
schema_sha256: 8e6ecfaa86e29d7c63bb937d3f0f27b8243a39b9ef13fc77181dc937f1693ea8
parameter_sha256: 7b65fd2f9ee487cc413f5081f8808453e429661edb6388e748ec5cb766743342
```

The three hashes use UTF-8. The prompt hash covers the exact prompt shown in the
Phase 0C trajectory. The schema and parameter-record hashes use JSON with keys
sorted lexicographically at every level and separators `,` and `:` with no
added whitespace. The exact canonical parameter-record preimage was:

```json
{"max_output_tokens":100,"model":"gpt-5.6-terra","prompt_sha256":"81a5e98cd1a2a3930a543fbb29f44503864be5133430459c8fe92e539192a870","reasoning_effort":"none","schema_sha256":"8e6ecfaa86e29d7c63bb937d3f0f27b8243a39b9ef13fc77181dc937f1693ea8","store":false,"temperature":"omitted","tools":[],"transport_retries":0}
```

The request failed before a response or provider usage record was created; no
second request was attempted. `gpt-5.6-terra` remains the requested candidate,
not a verified or locked runtime. The candidate parameters remain provisional,
including the proposed maximum of one model call per system per case.

The planning estimate remains provisional under the assumptions recorded in
section 12: `$1.6128` per complete 72-call evaluation execution, and `$6.4512`
as a conservative total allowance for three such full executions plus one
additional 72-call development equivalent. Each complete execution is exactly
`12 cases x 2 systems x 3 runs = 72` only if each system makes at most one model
call per case per run. If implementation exceeds that rule, provider-measured
call count, token usage, and cost must replace the estimate.

## 19. Specification-amendment state

`docs/AMENDMENT_001_MODEL_ID.md` remains provisional and unchanged in Phase 0C.
Section E authorized updating it only after a successful API response. The
failed Phase 0C request is instead recorded in this preflight and the Phase 0C
trajectory.
`docs/AMENDMENT_002_RUNTIME_PARAMETERS.md` was not created: calling a parameter
set “verified” without a successful model response would be false. The final
specification's `temperature: 0` row remains unamended. A later successful
preflight must create Amendment 002 with every required reconciliation before
corpus drafting.

## 20. Reviewer and scope status

**INDEPENDENT-MODEL REVIEW SUBSTITUTION — CLAUDE CODE**

Status: **PENDING DRAFT EVALUATION CORPUS**.

The future review remains read-only, is not a second-human review, is weaker
than independent qualified-human label review, and is separate from the
qualified-human execution approval gate. Claude Code was not invoked in Phase
0C.

No ProdGuard evaluation corpus, case, contract, fixture, label, detector,
parser implementation, deterministic rule, baseline runner, analysis agent,
sandbox executor, verifier, report generator, or UI was created.

## 21. Phase 0C blockers and stop state

1. The one approved Phase 0C SQL container is exhausted. Authentication failed,
   neither SELECT returned, and the in-child environment-entry removal check
   did not pass. A new container requires new human approval and a revised,
   verified secret-transfer/cleanup approach.
2. The one approved Phase 0C API request is exhausted. It returned HTTP 429
   `insufficient_quota`; runtime model identity, usage, parameters, and
   amendments remain unlocked. Any retry requires new human approval and
   verified API billing/credit availability.
3. Evaluation corpus drafting remains gated by successful local preflight.

**BLOCKED**


---

# Phase 0D - final SQL and model preflight recovery

**Captured:** 2026-08-29 19:10 through 19:40 -04:00
**Branch:** main
**Starting commit:** bd5706aef5ad8745859c0bf01670bea428f0d4f3
**Phase 0D result:** **BLOCKED**

The human first provided a short Phase 0D authorization for exactly one
no-retry Terra request. That earlier request, made with the then-current key,
returned HTTP 429 insufficient quota. After the detailed Phase 0D instruction
and a further key replacement, the human explicitly authorized a new request
and ordered the SQL smoke attempt first. The one authorized SQL container
reached readiness, but sqlcmd failed authentication with SQL Server error
18456, state 7. The container and all scoped resources were removed. Section C
requires a terminal stop after that login failure, so the newly authorized API
request was not made and remains unused. No retry, second SQL container,
alternate model, model-list request, or product/evaluation implementation was
attempted.

## 22. Phase 0D status summary

| Gate | Status | Evidence |
| --- | --- | --- |
| Docker daemon | PASS | Server 28.3.2 responded on context desktop-linux |
| Pinned SQL image | PASS | Local image ID equals the approved digest |
| Phase 0D SQL smoke | **BLOCKED** | SQL Server became ready; the single sqlcmd batch exited 1 with login error 18456, state 7 |
| Phase 0D SQL container lifecycle | PASS | Exactly one container was created and removed; zero matching containers, ProdGuard volumes, and ProdGuard networks remain |
| SQL credential non-persistence | **BLOCKED UNDER STRICT READING** | Bare Docker environment transfer necessarily created transient container metadata; strict zero-persistence is incompatible with that mandated mechanism |
| SQL Server runtime version/edition | UNAVAILABLE | Login failed before either approved SELECT returned a result |
| Current API-key variable presence | PASS | A fresh process reported OPENAI_API_KEY present and non-empty; its value was not inspected or emitted |
| Earlier Terra request | **BLOCKED** | The earlier, now-replaced key received HTTP 429 insufficient quota |
| Newly authorized Terra request | NOT ATTEMPTED | The required SQL-first sequence stopped at the SQL login failure |
| Current organization/project association | HUMAN-ATTESTED; RUNTIME UNVERIFIED | The current key was not sent to the provider |
| Runtime model lock | **BLOCKED** | No successful model response or provider usage record |
| Amendment 001 | UNCHANGED | Successful-finalization condition was not met |
| Amendment 002 | NOT CREATED | No verified parameter set exists |
| Reviewer | PENDING | Independent-model substitution remains pending draft corpus |

## 23. SQL credential-transfer correction and result

The detailed instruction resolved Phase 0C's credential ambiguity with one
source of truth. One cryptographically random 32-character ASCII password was
held only in a parent local variable and inserted only into the docker-run
child environment created with System.Diagnostics.ProcessStartInfo and
UseShellExecute false. Docker received the bare `--env MSSQL_SA_PASSWORD`
option. Inside the container, Bash derived SQLCMDPASSWORD from the container's
own MSSQL_SA_PASSWORD value. Neither credential variable was added to the
parent environment. No password value is present in the retained transcript or
artifacts; it was not hashed into an artifact, written to a repository/file
evidence artifact, or committed.
The bare Docker environment transfer necessarily made the value transiently
inspectable in the child/container configuration until container removal; this
is not represented as zero transient Docker metadata. Under a strict reading
of "never persist," that constraint was not met and cannot be reconciled with
the simultaneously mandated Docker environment mechanism.

An initial orchestration wrapper terminated before `docker run` because of a
nested here-string delimiter collision. It returned exit code 0 with no output.
Immediate read-only checks found zero matching containers and both host
credential-variable names absent, so no container authorization had been
consumed. The corrected wrapper then made the one and only container attempt.

Sanitized docker-run shape:

~~~text
System.Diagnostics.ProcessStartInfo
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

The container used no published host port, no mount, network mode `none`, and
restart policy `no`. SQL Server readiness was observed on poll 13 at
2026-08-29T23:37:45.2975530+00:00, 23.475 seconds after creation. The verified
client path was `/opt/mssql-tools18/bin/sqlcmd`. The retained sqlcmd shape was:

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
native SQL Server or LocalDB instance was contacted. Sanitized result:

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
SQL_READINESS_SECONDS=23.475
SQLCMD_PATH=/opt/mssql-tools18/bin/sqlcmd
SQLCMD_PATH_EXECUTABLE=PASS
SQLCMD_EXIT_CODE=1
SQLCMD_ERROR=Login failed for user 'sa'.
SQLSERVER_ERROR=18456
SQLSERVER_ERROR_SEVERITY=14
SQLSERVER_ERROR_STATE=7
SmokeResult=UNAVAILABLE
SQLSERVER_VERSION=UNAVAILABLE
SQLSERVER_EDITION=UNAVAILABLE
PASSWORD_VALUE_OUTPUT_TO_RETAINED_TRANSCRIPT=False
PASSWORD_FILE_OR_ARTIFACT_PERSISTED=False
PASSWORD_TRANSIENT_DOCKER_METADATA=UNTIL_CONTAINER_REMOVAL
PASSWORD_ABSENCE_FROM_RAW_INSPECT_CAPTURE=UNVERIFIED
MSSQL_SA_PASSWORD_ADDED_TO_PARENT=False
SQLCMDPASSWORD_ADDED_TO_PARENT=False
~~~

Relevant sanitized SQL Server log lines:

~~~text
Failed to open password policy registry path. Using default password policy values.
2026-08-29 23:37:44.38 spid46s     Password policy update was successful.
2026-08-29 23:37:47.22 Logon       Error: 18456, Severity: 14, State: 7.
2026-08-29 23:37:47.22 Logon       Login failed for user 'sa'. Reason: An error occurred while evaluating the password. [CLIENT: 127.0.0.1]
~~~

The wrapper retained only selected non-secret inspection results, but its exact
Docker-inspect field-scoping was not preserved. Therefore the evidence cannot
prove that a raw in-memory inspect capture excluded Config.Env, although no
credential value reached the retained transcript or artifacts. The finally
path cleared the local password character storage where practical, disposed
the child process, and removed the container. Fresh-process cleanup evidence:

~~~text
CONTAINER_REMOVE_EXIT_CODE=0
PHASE0D_CONTAINER_COUNT=0
PRODGUARD_VOLUME_COUNT=0
PRODGUARD_NETWORK_COUNT=0
MSSQL_SA_PASSWORD_present=False
SQLCMDPASSWORD_present=False
OPENAI_API_KEY_present=True
OPENAI_API_KEY_non_empty=True
CONTAINER_CLEANUP=PASS
SQL_SMOKE_RESULT=BLOCKED
~~~

Container removal makes the live container configuration unavailable; it is
not evidence of forensic erasure from Docker's lower-level storage. The login
failure does not satisfy the SQL pass criteria. Per Section C, no second
container was started and Phase 0D stopped as BLOCKED.

## 24. OpenAI model-verification result

The human stated that the organization had a $10.00 prepaid balance,
auto-reload was disabled, a new project-scoped restricted key had List Models
Read and Responses Write while every other permission was None, the key had
replaced OPENAI_API_KEY in the Windows user environment, and Codex plus all
parent terminals had been restarted. These are human-attested facts; no billing
endpoint was queried and no key value was inspected. A fresh process confirmed
only that OPENAI_API_KEY was present and non-empty.

The repository virtual environment independently reported OpenAI Python SDK
3.6.0. The exact official
[GPT-5.6 Terra model page](https://developers.openai.com/api/docs/models/gpt-5.6-terra)
was retrieved on 2026-08-29 and confirms Responses API and Structured Outputs
support. Documentation availability is not runtime-access proof.

Before the current key replacement, an earlier short-turn authorization was
used for a request with Terra, reasoning effort none, omitted temperature, a
100-token output cap, no tools, store false, strict JSON Schema, no
private/project content, and transport retries zero. That earlier request used
the then-current key and returned:

~~~text
timestamp_utc=2026-08-29T23:10:06.409364+00:00
http_status=429
x_request_id=req_291da6bc961048f588bb6d52f2378497
sdk_exception_type=RateLimitError
provider_error_type=insufficient_quota
provider_error_code=credit_balance_exhausted
requested_model=gpt-5.6-terra
response.model=UNAVAILABLE
sdk_version=3.6.0
input_tokens=UNAVAILABLE
output_tokens=UNAVAILABLE
reasoning_tokens=UNAVAILABLE
safe_rate_limit_metadata=UNAVAILABLE
prompt_sha256=81a5e98cd1a2a3930a543fbb29f44503864be5133430459c8fe92e539192a870
schema_sha256=8e6ecfaa86e29d7c63bb937d3f0f27b8243a39b9ef13fc77181dc937f1693ea8
parameter_sha256=bff9a75abeb8b64c0f529b27e69f529d695023e0190f156e2520292abf867634
~~~

The hashes were independently recomputed from retained neutral request
preimages. The earlier response contained no organization/project identifier.
It says nothing about the newly installed key.

The human explicitly authorized one new no-retry request with the corrected key
and ordered the SQL smoke attempt first. The SQL login failure triggered
Section C's stop condition before that API step. Consequently, the current key
was never sent to the provider, its organization/project association remains
runtime-unverified, and the new authorization remains unused:

~~~text
OPENAI_API_KEY_present=True
OPENAI_API_KEY_non_empty=True
CURRENT_KEY_AUTHENTICATED_REQUESTS_BY_PHASE0D=0
NEWLY_AUTHORIZED_REQUEST=NOT_ATTEMPTED
requested_model=gpt-5.6-terra
response.model=UNAVAILABLE
sdk_version=3.6.0
x_request_id=UNAVAILABLE
input_tokens=UNAVAILABLE
output_tokens=UNAVAILABLE
reasoning_tokens=UNAVAILABLE
safe_rate_limit_metadata=UNAVAILABLE
~~~

No retry, substitute-model request, model-list request, or preliminary
authenticated request was made with the current key.

## 25. Amendment, parameter, and cost state

Current-key model verification did not run because the SQL gate failed, so
docs/AMENDMENT_001_MODEL_ID.md remains unchanged and provisional.
docs/AMENDMENT_002_RUNTIME_PARAMETERS.md was not created. The governing
specification's temperature-zero row remains unsuperseded.

Finalized model parameters: **NONE**. The model remains unlocked.

The retained provisional candidate, not a verified configuration, is:

~~~yaml
model: gpt-5.6-terra
reasoning_effort: medium
temperature: omitted
max_output_tokens: 1200
transport_retries: 1
semantic_retries: 0
evaluation_runs: 3
maximum_model_calls_per_system_per_case: 1
~~~

The planning basis remains 12 cases x 2 systems x 3 runs = 72 calls:
$1.6128 per complete 72-call evaluation execution and $6.4512 as a
conservative allowance for three complete executions plus one 72-call
development equivalent. Provider-measured usage and actual cost for the
newly authorized request are unavailable because it was not made. The reported
$10.00 balance exceeds the planning allowance arithmetically, but current-key
runtime access remains unverified.

## 26. Reviewer and scope status

**INDEPENDENT-MODEL REVIEW SUBSTITUTION — CLAUDE CODE**

Status: **PENDING DRAFT EVALUATION CORPUS**.

Claude Code was not invoked. This remains read-only, is not a second-human
review, is weaker than independent qualified-human review, and is separate from
the qualified-human execution approval gate.

No ProdGuard evaluation corpus, case, contract, fixture, label, parser
implementation, detector, deterministic rule, baseline runner, analysis agent,
sandbox executor, verifier, report generator, or UI was created.

## 27. Phase 0D blockers and stop state

1. The one authorized Phase 0D SQL container reached readiness, but the sole
   sqlcmd batch failed with SQL Server error 18456, severity 14, state 7:
   authentication failed while evaluating the password.
2. Strict zero-persistence was not achieved: the mandated bare Docker
   environment mechanism necessarily made the password transiently inspectable
   in container metadata, and the retained command record cannot prove raw
   inspect capture was field-scoped away from Config.Env.
3. Section C requires stopping after the login failure and prohibits starting
   another container. The disposable container and all scoped resources were
   removed successfully.
4. The newest authorized Terra request was not made, so current-key runtime
   model identity, token usage, measured cost, and safe rate-limit metadata are
   unavailable. Model parameters remain unlocked.
5. Amendment 001 therefore remains provisional and unchanged; Amendment 002
   does not exist.
6. Evaluation-corpus drafting remains gated by successful local preflight.

**BLOCKED**
