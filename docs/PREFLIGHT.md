# ProdGuard SQL - Phase 0A local preflight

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

The pre-existing audit covered every one of the 144 files outside `.git`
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
    |-- .pytest_cache\                         3 pre-existing cache files
    |-- pytest-cache-files-kt3g7y2p\           pre-existing empty directory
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

The folder does, however, contain pre-existing generic runnable implementation
code in `frontier-kit/src`, `frontier-kit/evals`, and `frontier-kit/tests`, plus:

- a deterministic offline model stub;
- generic baseline and advanced agents;
- 11 placeholder evaluation cases using `success_rate` rather than ProdGuard's
  locked 12-case critical-defect F1 design;
- 97 generated trajectory files and generated baseline/advanced/comparison
  results from a prior Linux CPython 3.10.12 stub run;
- a pytest cache.

Those artifacts are scaffolding/examples, not current ProdGuard evidence. The
generated comparison also has a pre-existing category-report mismatch: the
report reader expects `pass_rate`, while the summarizer emits
`primary_outcome`. No correction was made in this phase.

### Active, superseded, and supporting documents

| Document or artifact | Status |
| --- | --- |
| `PRODGUARD_SPEC_V2_FINAL.md` | **Active and primary.** Declares itself FINAL and approved for local preflight. |
| `IMPLEMENTATION_HANDOFF.md` | **Active but subordinate.** Explicitly names the final spec as governing. |
| `micro1 - First Hackathon97ce7c5.pdf` | **Active competition brief/rules**, subject to the local provenance limitation above. |
| `frontier-kit/README.md` and `frontier-kit/docs/*` | **Supporting pre-existing hackathon scaffolding/templates**, not a ProdGuard product specification. |
| `PRODGUARD_SPEC.md` (V1) | **Obsolete and absent.** Superseded by V2 FINAL. |
| `PRODGUARD_SPEC_V2.md` | **Obsolete and absent.** Superseded by V2 FINAL. |
| Generic 11-case task set, stub prompts, and generated results | **Placeholder/generated prior art**, not the future frozen ProdGuard evaluation set or headline evidence. |

### Final specification versus handoff

No direct material normative contradiction was found. The handoff correctly
declares the final specification governing and follows its gate sequence. These
qualifications must remain visible:

1. Both documents say there is "no implementation code." Read literally, that
   is false because the folder has generic runnable frontier-kit code and
   generated outputs. The accurate interpretation is "no ProdGuard-specific
   implementation, detector, or frozen evaluation set." Handoff section 8
   partially supplies that qualifier by identifying the frontier-kit as
   pre-existing scaffolding.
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
8. **Pre-existing generic results can be mistaken for ProdGuard evidence.** The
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
