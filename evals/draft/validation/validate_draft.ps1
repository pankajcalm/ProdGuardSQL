[CmdletBinding()]
param()

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

Write-Output ("POWERSHELL_EDITION: {0}" -f $PSVersionTable.PSEdition)
Write-Output ("POWERSHELL_VERSION: {0}" -f $PSVersionTable.PSVersion.ToString())

$repoRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..'))
$pythonPath = Join-Path $repoRoot '.venv\Scripts\python.exe'
$validatorPath = Join-Path $PSScriptRoot 'validate_draft.py'

if (-not (Test-Path -LiteralPath $pythonPath -PathType Leaf)) {
    Write-Output 'SQL_EXECUTION_VALIDATION: PENDING'
    Write-Output 'DRAFT_CORPUS_STRUCTURE: BLOCKED'
    Write-Error "Repository Python was not found: $pythonPath"
    exit 1
}

if (-not (Test-Path -LiteralPath $validatorPath -PathType Leaf)) {
    Write-Output 'SQL_EXECUTION_VALIDATION: PENDING'
    Write-Output 'DRAFT_CORPUS_STRUCTURE: BLOCKED'
    Write-Error "Python validator was not found: $validatorPath"
    exit 1
}

& $pythonPath $validatorPath
$validatorExitCode = $LASTEXITCODE
Write-Output ("PYTHON_VALIDATOR_EXIT_CODE: {0}" -f $validatorExitCode)
exit $validatorExitCode
