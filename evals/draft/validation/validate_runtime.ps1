[CmdletBinding()]
param(
    [Parameter(Position = 0, ValueFromRemainingArguments = $true)]
    [object[]] $UnexpectedArguments = @()
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

if ($PSBoundParameters.Count -ne 0 -or $UnexpectedArguments.Count -ne 0) {
    Write-Output 'RUNTIME_HARNESS: BLOCKED'
    Write-Output 'SANITIZED_FAILURE: validate_runtime.ps1 accepts no arguments.'
    exit 2
}

Write-Output ("POWERSHELL_EDITION: {0}" -f $PSVersionTable.PSEdition)
Write-Output ("POWERSHELL_VERSION: {0}" -f $PSVersionTable.PSVersion.ToString())
Write-Output 'RUNTIME_HARNESS_MODE: R4C_OFFLINE_ONLY'
Write-Output 'LIVE_SQL_EXECUTION: REFUSED_REQUIRES_SEPARATE_HUMAN_AUTHORIZATION'

$repoRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..\..'))
$pythonPath = Join-Path $repoRoot '.venv\Scripts\python.exe'
$validatorPath = Join-Path $PSScriptRoot 'validate_runtime.py'
$testsPath = Join-Path $PSScriptRoot 'tests'

if (-not (Test-Path -LiteralPath $pythonPath -PathType Leaf)) {
    Write-Output 'RUNTIME_HARNESS: BLOCKED'
    Write-Error 'Repository-local Python is unavailable.'
    exit 1
}

if (-not (Test-Path -LiteralPath $validatorPath -PathType Leaf)) {
    Write-Output 'RUNTIME_HARNESS: BLOCKED'
    Write-Error 'The fixed offline runtime harness is unavailable.'
    exit 1
}

if (-not (Test-Path -LiteralPath $testsPath -PathType Container)) {
    Write-Output 'RUNTIME_HARNESS: BLOCKED'
    Write-Error 'The fixed offline runtime-harness tests are unavailable.'
    exit 1
}

# This invocation is internally fixed.  The Python entry point performs only
# pure offline self-checks and exposes no live-execution toggle.  The separate
# R4D entry point is never invoked by this wrapper.
& $pythonPath -B $validatorPath
$validatorExitCode = $LASTEXITCODE
Write-Output ("PYTHON_RUNTIME_HARNESS_EXIT_CODE: {0}" -f $validatorExitCode)
if ($validatorExitCode -ne 0) {
    exit $validatorExitCode
}

& $pythonPath -B -m unittest discover -s $testsPath -p 'test_*.py' -v
$testExitCode = $LASTEXITCODE
Write-Output ("OFFLINE_RUNTIME_UNIT_TEST_EXIT_CODE: {0}" -f $testExitCode)
Write-Output 'LIVE_SQL_EXECUTION_AFTER_TESTS: NOT_INVOKED'
exit $testExitCode
