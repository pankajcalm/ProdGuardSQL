# Phase 0A Codex build trajectory

**Task:** ProdGuard SQL local preflight only  
**Workspace:** `C:\DEV\ProdGuardSQL`  
**Captured:** 2026-08-29, America/New_York  
**Agent role:** primary local implementation agent, operating in audit-only mode

## Instruction received

Perform Phase 0A local preflight and stop before product implementation. Read
every project file and the four governing sources; report filesystem and Git
state; initialize Git only if absent; capture the complete output of the seven
specified Docker, LocalDB, and WSL commands; inspect host capacity, SQL options,
port 1433, and API-variable-name presence without exposing values; conditionally
handle the SQL Server 2022 image only when Docker is healthy and only pull after
approval; record reviewer status as `UNRESOLVED`; create `docs/PREFLIGHT.md` and
this trajectory; then stop with the required readiness/block status.

The instruction expressly prohibited creation or implementation of detectors,
the parser, deterministic rules, baseline runner, analysis agent, sandbox
executor, verifier, report/UI, evaluation scripts, or labels. It also prohibited
SQL execution, production/employer database access, authenticated paid API calls,
credential exposure, and unapproved container changes.

## Actions taken

1. Read the PDF workflow instructions because the official hackathon PDF had to
   be visually inspected as well as text-extracted.
2. Enumerated every file and directory outside `.git` internals.
3. Read and hashed all 144 pre-existing files. Parsed every JSON/JSONL artifact,
   read all source/configuration/Markdown files, compared every ZIP entry with
   the extracted frontier-kit, and reviewed all 10 PDF pages.
4. Checked whether the root was a Git repository. It was not, so ran the
   expressly authorized `git init` and recorded branch/HEAD/status.
5. Ran the seven required system commands without starting or modifying any
   service, container, distribution, or database instance.
6. Ran additional read-only checks for Docker CLI/context, WSL version, Docker
   data-drive location, RAM, disk space, LocalDB versions/states, existing SQL
   Server engine services/versions, TCP 1433, and environment-variable-name
   presence.
7. Did not enter the image availability/pull step because Docker's daemon was
   unhealthy.
8. Did not make an authenticated API call because Phase 0A forbids it.
9. Recorded reviewer status as unresolved and preserved the disclosed
   independent-model fallback boundary.
10. Created only the two requested Markdown records.

Three parallel read-only subaudits were used: complete project/spec inspection,
Windows/Docker/SQL/API-name inspection, and full PDF visual/text review. Their
findings were reconciled by the primary agent before documentation.

## Commands run and tool-output references

The complete required outputs and exit codes are preserved in
`docs/PREFLIGHT.md`, section 2. Additional sanitized outputs are in sections 3
and 4.

### Project and Git inspection

```powershell
Get-Location
Get-ChildItem -Force
Get-ChildItem -Recurse -Force -File
Get-FileHash -Algorithm SHA256 <each project file>
git rev-parse --is-inside-work-tree
git status --short --branch
git branch --show-current
git rev-parse HEAD
git init
```

Key outputs:

- Initial repository check: exit 128, not a Git repository.
- `git init`: succeeded.
- Branch: `master`.
- HEAD: unresolved/unborn; no commits.
- Initial content: untracked.
- File audit: 144 pre-existing files outside `.git` internals.
- ZIP comparison: 140/140 file entries match extracted SHA-256 values.
- Trajectory parse: 97 files, 657 records, zero invalid JSON lines.

### Governing-source inspection

```powershell
Get-Content -LiteralPath PRODGUARD_SPEC_V2_FINAL.md
Get-Content -LiteralPath IMPLEMENTATION_HANDOFF.md
Get-Content -LiteralPath frontier-kit\README.md
Get-Content -LiteralPath frontier-kit\docs\*.md
Get-Content -LiteralPath frontier-kit\src\*.py
Get-Content -LiteralPath frontier-kit\evals\*
Get-Content -LiteralPath frontier-kit\tests\*
pdfinfo "micro1 - First Hackathon97ce7c5.pdf"
```

The PDF was additionally rendered page-by-page and all 10 pages were visually
reviewed. No project PDF was edited or re-exported.

### Required host commands

```powershell
docker version
docker info --format "{{.ServerVersion}}"
docker context show
docker ps
sqllocaldb info
wsl --status
wsl -l -v
```

Key outputs:

- Docker CLI: 28.3.2.
- Docker context: `desktop-linux`.
- Docker server calls: exit 1, missing Docker Desktop Linux engine named pipe.
- LocalDB instances: `MSSQLLocalDB`, `<REDACTED_LOCALDB_INSTANCE>`.
- WSL default version: 2; Ubuntu and docker-desktop exist, both stopped.

### Additional read-only commands

```powershell
docker --version
docker context inspect desktop-linux
wsl --version
sqllocaldb versions
sqllocaldb info MSSQLLocalDB
sqllocaldb info <REDACTED_LOCALDB_INSTANCE>
Get-CimInstance Win32_ComputerSystem
Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'"
Get-CimInstance Win32_Service
Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Microsoft SQL Server\Instance Names\SQL'
Get-NetTCPConnection -LocalPort 1433 -State Listen
Test-Path Env:ANTHROPIC_API_KEY
Test-Path Env:OPENAI_API_KEY
```

Key sanitized outputs:

- WSL 2.5.10.0 available.
- Physical RAM: 67,999,420,416 bytes (63.33 GiB).
- Docker image data is on `C:`; capture-time free space:
  93,105,393,664 bytes (86.71 GiB).
- LocalDB 2019 and 2025 instances exist but are stopped; installed LocalDB
  versions also include 2016.
- Two running SQL Server 2022 Engine services exist; private named-instance
  identifiers were redacted and no connection was attempted.
- No listener on TCP port 1433.
- `ANTHROPIC_API_KEY`: absent.
- `OPENAI_API_KEY`: present.
- No environment-variable value was read or printed.

## Approvals requested

No interactive approval was requested during this phase.

- Git initialization did not need a new checkpoint because the instruction
  expressly authorized it if the folder was not already a repository.
- Image-pull approval was not requested because the prerequisite healthy Docker
  daemon was absent; no pull could properly proceed.
- An authenticated API-call approval was not requested because the instruction
  expressly prohibited such a call in Phase 0A.

Future explicit approvals/checkpoints:

1. After Docker is healthy, approval before pulling
   `mcr.microsoft.com/mssql/server:2022-latest`.
2. Approval and billing/quota confirmation before an authenticated provider call.
3. Explicit sandbox/isolation authorization before contacting any existing SQL
   Server installation.
4. Human decision on reviewer identity or the disclosed independent-model label
   review fallback.

## Failures and blocked checks

1. Initial Git probes failed with exit 128 because the root was not a repository.
   This was resolved only by the authorized `git init`; HEAD remains unborn.
2. `docker version`, formatted `docker info`, and `docker ps` failed with exit 1
   because the Docker Desktop Linux-engine named pipe does not exist. The daemon
   is not healthy.
3. Image availability, pull, and digest capture were skipped because their
   healthy-daemon prerequisite failed.
4. The raw WSL console stream contained UTF-16 NUL bytes in the capture shell.
   It was decoded for documentation without omitting textual content.
5. A delegated first attempt at a presence-only API wrapper had a PowerShell
   parser error (`An empty pipe element is not allowed`) and emitted no secret or
   key value. The corrected `Test-Path Env:<NAME>` check succeeded.
6. PDF page rendering created 10 PNGs in an exact task-specific operating-system
   temporary directory outside the repository. Two cleanup attempts were
   rejected by execution policy even after target verification. The files are
   renderings of the local governing PDF only; no credentials are present. The
   private absolute path is redacted.

## Human checkpoints and unresolved decisions

- Docker Desktop must be started or repaired by a human before the Docker gate
  can be rerun.
- The official SQL Server image cannot be pulled until Docker is healthy and a
  human approves the pull.
- LocalDB is only a candidate development fallback. Adopting it for published
  evidence requires an explicit spec/reproduction amendment.
- Existing SQL Server services may contain private or employer data; they remain
  untouched and out of scope.
- Runtime model identity, dated snapshot, entitlement, billing, quota, and price
  remain unverified until a later approved authenticated check.
- Evaluation-set reviewer status is `UNRESOLVED`. No second human reviewer is
  claimed. The planned independent Claude Code review is a weaker label-review
  substitution and is not a qualified-human operational approval.

## Final result

Files created in the repository:

- `docs/PREFLIGHT.md`
- `trajectories/build/PHASE_0A_CODEX.md`

Final Git status:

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

No product implementation or evaluation content was created. Docker and the
official SQL Server sandbox are blocked; model identity and reviewer identity
remain unresolved.

**BLOCKED**
