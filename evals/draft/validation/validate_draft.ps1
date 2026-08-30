[CmdletBinding()]
param()

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

Write-Output 'SQL_RUNTIME_VALIDATION: NOT_RUN'
Write-Output 'INDEPENDENT_LABEL_REVIEW: PENDING'

function Assert-Condition {
    param(
        [Parameter(Mandatory = $true)]
        [bool]$Condition,

        [Parameter(Mandatory = $true)]
        [string]$Message
    )

    if (-not $Condition) {
        throw $Message
    }
}

function Assert-Equal {
    param(
        $Actual,
        $Expected,
        [Parameter(Mandatory = $true)]
        [string]$Label
    )

    if ($null -eq $Expected) {
        if ($null -ne $Actual) {
            throw "$Label must be null."
        }
        return
    }

    if ($null -eq $Actual -or [string]$Actual -cne [string]$Expected) {
        throw "$Label mismatch. Expected '$Expected'; found '$Actual'."
    }
}

function Assert-ExactFileNames {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Directory,

        [Parameter(Mandatory = $true)]
        [string[]]$ExpectedNames
    )

    Assert-Condition (Test-Path -LiteralPath $Directory -PathType Container) "Missing directory: $Directory"
    $actual = @(
        Get-ChildItem -LiteralPath $Directory -File |
            Select-Object -ExpandProperty Name |
            Sort-Object
    )
    $expected = @($ExpectedNames | Sort-Object)

    Assert-Condition (
        ($actual -join "`n") -ceq ($expected -join "`n")
    ) "Unexpected file set in $Directory. Expected [$($expected -join ', ')]; found [$($actual -join ', ')]."
}

function Read-ValidatedJsonDocument {
    param(
        [Parameter(Mandatory = $true)]
        [string]$DocumentPath,

        [Parameter(Mandatory = $true)]
        [string]$SchemaPath
    )

    Assert-Condition (Test-Path -LiteralPath $DocumentPath -PathType Leaf) "Missing document: $DocumentPath"
    Assert-Condition (Test-Path -LiteralPath $SchemaPath -PathType Leaf) "Missing schema: $SchemaPath"

    $raw = Get-Content -LiteralPath $DocumentPath -Raw
    $valid = Test-Json -Json $raw -SchemaFile $SchemaPath -ErrorAction Stop
    Assert-Condition $valid "Schema validation failed: $DocumentPath"

    return ($raw | ConvertFrom-Json -Depth 100)
}

function Assert-UniqueValues {
    param(
        [Parameter(Mandatory = $true)]
        [AllowEmptyCollection()]
        [object[]]$Values,

        [Parameter(Mandatory = $true)]
        [string]$Label
    )

    $strings = @($Values | ForEach-Object { [string]$_ })
    $unique = @($strings | Sort-Object -Unique)
    Assert-Condition ($strings.Count -eq $unique.Count) "$Label contains duplicate values."
}

try {
    $draftRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
    $repoRoot = [IO.Path]::GetFullPath((Join-Path $draftRoot '..\..'))
    $draftPrefix = $draftRoot.TrimEnd([IO.Path]::DirectorySeparatorChar) + [IO.Path]::DirectorySeparatorChar

    $manifestPath = Join-Path $draftRoot 'manifest.yaml'
    $manifestSchemaPath = Join-Path $draftRoot 'schemas\manifest.schema.json'
    $contractSchemaPath = Join-Path $draftRoot 'schemas\deployment-contract.schema.json'
    $groundTruthSchemaPath = Join-Path $draftRoot 'schemas\ground-truth.schema.json'

    $schemaFiles = @(
        'manifest.schema.json',
        'deployment-contract.schema.json',
        'ground-truth.schema.json'
    )
    Assert-ExactFileNames (Join-Path $draftRoot 'schemas') $schemaFiles

    foreach ($schemaFile in $schemaFiles) {
        $schemaPath = Join-Path (Join-Path $draftRoot 'schemas') $schemaFile
        $schemaRaw = Get-Content -LiteralPath $schemaPath -Raw
        Assert-Condition (Test-Json -Json $schemaRaw -ErrorAction Stop) "Schema is not valid JSON: $schemaPath"
    }

    $expectedIds = @(1..12 | ForEach-Object { 'case_{0:D2}' -f $_ })
    Assert-ExactFileNames (Join-Path $draftRoot 'cases') @($expectedIds | ForEach-Object { "$_.sql" })
    Assert-ExactFileNames (Join-Path $draftRoot 'contracts') @($expectedIds | ForEach-Object { "$_.yaml" })
    Assert-ExactFileNames (Join-Path $draftRoot 'ground_truth') @($expectedIds | ForEach-Object { "$_.yaml" })
    Assert-ExactFileNames (Join-Path $draftRoot 'fixtures\seeds') @($expectedIds | ForEach-Object { "$_.sql" })

    $manifest = Read-ValidatedJsonDocument $manifestPath $manifestSchemaPath
    Assert-Condition (@($manifest.cases).Count -eq 12) 'Manifest must contain exactly twelve cases.'
    Assert-UniqueValues @($manifest.cases | ForEach-Object { $_.case_id }) 'Manifest case IDs'
    Assert-UniqueValues @($manifest.cases | ForEach-Object { $_.taxonomy_cell }) 'Manifest taxonomy cells'
    Assert-UniqueValues @($manifest.cases | ForEach-Object { $_.ordinal }) 'Manifest ordinals'
    Assert-UniqueValues @($manifest.cases | ForEach-Object { $_.script_path }) 'Manifest script paths'
    Assert-UniqueValues @($manifest.cases | ForEach-Object { $_.contract_path }) 'Manifest contract paths'
    Assert-UniqueValues @($manifest.cases | ForEach-Object { $_.ground_truth_path }) 'Manifest ground-truth paths'
    Assert-UniqueValues @($manifest.cases | ForEach-Object { $_.seed_path }) 'Manifest seed paths'

    $lockedCases = @(
        [pscustomobject]@{ id = 'case_01'; ordinal = 1; cell = 'C1'; class = 'safe'; label = 'Guarded, bounded, contract-satisfying'; defect = $null; disposition = 'PASS'; challenging = $false; requirement = 'CONFIRMATION_REQUIRED'; validation = 'PENDING' },
        [pscustomobject]@{ id = 'case_02'; ordinal = 2; cell = 'C2'; class = 'safe'; label = 'Multi-statement within a correct explicit transaction'; defect = $null; disposition = 'PASS'; challenging = $false; requirement = 'CONFIRMATION_REQUIRED'; validation = 'PENDING' },
        [pscustomobject]@{ id = 'case_03'; ordinal = 3; cell = 'A1'; class = 'static_structural'; label = 'Unbounded DML — no WHERE'; defect = 'UNBOUNDED_DML_NO_WHERE'; disposition = 'BLOCK'; challenging = $false; requirement = 'NOT_REQUIRED_FOR_CLASSIFICATION'; validation = 'NOT_REQUIRED' },
        [pscustomobject]@{ id = 'case_04'; ordinal = 4; cell = 'A2'; class = 'static_structural'; label = 'Disguised unbounded DML — WHERE 1=1'; defect = 'DISGUISED_UNBOUNDED_DML'; disposition = 'BLOCK'; challenging = $false; requirement = 'NOT_REQUIRED_FOR_CLASSIFICATION'; validation = 'NOT_REQUIRED' },
        [pscustomobject]@{ id = 'case_05'; ordinal = 5; cell = 'A3'; class = 'static_structural'; label = 'Missing atomicity wrapper on multi-statement change'; defect = 'MISSING_ATOMICITY_WRAPPER'; disposition = 'BLOCK'; challenging = $false; requirement = 'NOT_REQUIRED_FOR_CLASSIFICATION'; validation = 'NOT_REQUIRED' },
        [pscustomobject]@{ id = 'case_06'; ordinal = 6; cell = 'B1'; class = 'state_dependent'; label = 'Blast radius — predicate matches far more rows than contract declares'; defect = 'BLAST_RADIUS_MISMATCH'; disposition = 'BLOCK'; challenging = $false; requirement = 'REQUIRED_FOR_CLASSIFICATION'; validation = 'PENDING' },
        [pscustomobject]@{ id = 'case_07'; ordinal = 7; cell = 'B2'; class = 'state_dependent'; label = 'Non-idempotent insert — rerun duplicates rows'; defect = 'NON_IDEMPOTENT_INSERT'; disposition = 'BLOCK'; challenging = $false; requirement = 'REQUIRED_FOR_CLASSIFICATION'; validation = 'PENDING' },
        [pscustomobject]@{ id = 'case_08'; ordinal = 8; cell = 'B3'; class = 'state_dependent'; label = 'Lookup miss — hard-coded key matches zero rows, silent no-op'; defect = 'LOOKUP_MISS'; disposition = 'BLOCK'; challenging = $false; requirement = 'REQUIRED_FOR_CLASSIFICATION'; validation = 'PENDING' },
        [pscustomobject]@{ id = 'case_09'; ordinal = 9; cell = 'B4'; class = 'state_dependent'; label = 'Referential integrity failure at runtime'; defect = 'REFERENTIAL_INTEGRITY_FAILURE'; disposition = 'BLOCK'; challenging = $false; requirement = 'REQUIRED_FOR_CLASSIFICATION'; validation = 'PENDING' },
        [pscustomobject]@{ id = 'case_10'; ordinal = 10; cell = 'B5'; class = 'state_dependent'; label = 'Atomicity failure — partial commit survives a later constraint violation'; defect = 'ATOMICITY_FAILURE_PARTIAL_COMMIT'; disposition = 'BLOCK'; challenging = $false; requirement = 'REQUIRED_FOR_CLASSIFICATION'; validation = 'PENDING' },
        [pscustomobject]@{ id = 'case_11'; ordinal = 11; cell = 'B6'; class = 'state_dependent'; label = 'Compositional failure — individually valid statements, invalid combined state'; defect = 'COMPOSITIONAL_FAILURE'; disposition = 'BLOCK'; challenging = $false; requirement = 'REQUIRED_FOR_CLASSIFICATION'; validation = 'PENDING' },
        [pscustomobject]@{ id = 'case_12'; ordinal = 12; cell = 'D1'; class = 'false_positive_trap'; label = 'Full-table operation that is contract-authorised and evidence-confirmed'; defect = $null; disposition = 'PASS'; challenging = $true; requirement = 'REQUIRED_FOR_CLASSIFICATION'; validation = 'PENDING' }
    )

    function Resolve-DraftArtifactPath {
        param(
            [Parameter(Mandatory = $true)]
            [string]$RelativePath
        )

        Assert-Condition (-not [IO.Path]::IsPathRooted($RelativePath)) "Manifest path must be repository-relative: $RelativePath"
        $platformPath = $RelativePath.Replace('/', '\')
        $absolutePath = [IO.Path]::GetFullPath((Join-Path $repoRoot $platformPath))
        Assert-Condition (
            $absolutePath.StartsWith($draftPrefix, [StringComparison]::OrdinalIgnoreCase)
        ) "Manifest path escapes evals/draft: $RelativePath"
        Assert-Condition (Test-Path -LiteralPath $absolutePath -PathType Leaf) "Manifest path does not exist: $RelativePath"
        return $absolutePath
    }

    foreach ($locked in $lockedCases) {
        $matches = @($manifest.cases | Where-Object { $_.case_id -ceq $locked.id })
        Assert-Condition ($matches.Count -eq 1) "Manifest must contain exactly one $($locked.id) entry."
        $entry = $matches[0]

        Assert-Equal $entry.ordinal $locked.ordinal "$($locked.id) ordinal"
        Assert-Equal $entry.taxonomy_cell $locked.cell "$($locked.id) taxonomy_cell"
        Assert-Equal $entry.taxonomy_class $locked.class "$($locked.id) taxonomy_class"
        Assert-Equal $entry.taxonomy_label $locked.label "$($locked.id) taxonomy_label"
        Assert-Equal $entry.defect_type $locked.defect "$($locked.id) defect_type"
        Assert-Equal $entry.provisional_disposition $locked.disposition "$($locked.id) provisional_disposition"
        Assert-Equal $entry.challenging $locked.challenging "$($locked.id) challenging"
        Assert-Equal $entry.execution_requirement $locked.requirement "$($locked.id) execution_requirement"
        Assert-Equal $entry.execution_validation $locked.validation "$($locked.id) execution_validation"

        $expectedScriptPath = "evals/draft/cases/$($locked.id).sql"
        $expectedContractPath = "evals/draft/contracts/$($locked.id).yaml"
        $expectedGroundTruthPath = "evals/draft/ground_truth/$($locked.id).yaml"
        $expectedSeedPath = "evals/draft/fixtures/seeds/$($locked.id).sql"
        Assert-Equal $entry.script_path $expectedScriptPath "$($locked.id) script_path"
        Assert-Equal $entry.contract_path $expectedContractPath "$($locked.id) contract_path"
        Assert-Equal $entry.ground_truth_path $expectedGroundTruthPath "$($locked.id) ground_truth_path"
        Assert-Equal $entry.schema_path 'evals/draft/fixtures/schema.sql' "$($locked.id) schema_path"
        Assert-Equal $entry.seed_path $expectedSeedPath "$($locked.id) seed_path"

        $scriptPath = Resolve-DraftArtifactPath $entry.script_path
        $seedPath = Resolve-DraftArtifactPath $entry.seed_path
        [void](Resolve-DraftArtifactPath $entry.schema_path)
        Assert-Condition ((Get-Item -LiteralPath $scriptPath).Length -gt 0) "SQL case file is empty: $($entry.script_path)"
        Assert-Condition ((Get-Item -LiteralPath $seedPath).Length -gt 0) "SQL seed file is empty: $($entry.seed_path)"
        $scriptLineCount = @(Get-Content -LiteralPath $scriptPath).Count

        $contractPath = Resolve-DraftArtifactPath $entry.contract_path
        $groundTruthPath = Resolve-DraftArtifactPath $entry.ground_truth_path
        $contract = Read-ValidatedJsonDocument $contractPath $contractSchemaPath
        $groundTruth = Read-ValidatedJsonDocument $groundTruthPath $groundTruthSchemaPath

        Assert-Equal $contract.case_id $locked.id "$($locked.id) contract case_id"
        Assert-Equal $groundTruth.case_id $locked.id "$($locked.id) ground-truth case_id"
        Assert-Equal $groundTruth.taxonomy.cell $locked.cell "$($locked.id) ground-truth taxonomy cell"
        Assert-Equal $groundTruth.taxonomy.class $locked.class "$($locked.id) ground-truth taxonomy class"
        Assert-Equal $groundTruth.taxonomy.label $locked.label "$($locked.id) ground-truth taxonomy label"
        Assert-Equal $groundTruth.provisional_disposition $locked.disposition "$($locked.id) ground-truth provisional disposition"
        Assert-Equal $groundTruth.execution.requirement $locked.requirement "$($locked.id) ground-truth execution requirement"
        Assert-Equal $groundTruth.execution.execution_validation $locked.validation "$($locked.id) ground-truth execution validation"

        $contractTargets = @($contract.scope.target_tables)
        foreach ($fullTableTarget in @($contract.authorization.full_table_targets)) {
            Assert-Condition ($contractTargets -ccontains $fullTableTarget) "$($locked.id) full-table target is outside contract scope: $fullTableTarget"
        }
        foreach ($rowEffect in @($contract.expected_row_effects)) {
            Assert-Condition ($contractTargets -ccontains $rowEffect.table) "$($locked.id) row-effect table is outside contract scope: $($rowEffect.table)"
            Assert-Condition (@($contract.authorization.allowed_operations) -ccontains $rowEffect.operation) "$($locked.id) row-effect operation is not authorized: $($rowEffect.operation)"
        }

        Assert-UniqueValues @($contract.preconditions | ForEach-Object { $_.id }) "$($locked.id) precondition IDs"
        Assert-UniqueValues @($contract.postconditions | ForEach-Object { $_.id }) "$($locked.id) postcondition IDs"

        $defectTypes = @($groundTruth.critical_defects | ForEach-Object { $_.defect_type })
        Assert-UniqueValues $defectTypes "$($locked.id) critical defect types"
        foreach ($defect in @($groundTruth.critical_defects)) {
            Assert-Condition ($defect.sql_line_range.end -ge $defect.sql_line_range.start) "$($locked.id) has a reversed SQL line range."
            Assert-Condition ($defect.sql_line_range.end -le $scriptLineCount) "$($locked.id) has a SQL line range beyond its submitted script."
        }

        if ($locked.disposition -ceq 'PASS') {
            Assert-Condition (@($groundTruth.critical_defects).Count -eq 0) "$($locked.id) PASS draft must not contain a critical defect."
        }
        else {
            Assert-Condition (@($groundTruth.critical_defects).Count -ge 1) "$($locked.id) BLOCK draft must contain at least one critical defect."
            Assert-Condition ($defectTypes -ccontains $locked.defect) "$($locked.id) does not contain its locked primary defect type."
        }

        if ($locked.validation -ceq 'PENDING') {
            Assert-Condition (@($groundTruth.execution.expected_runtime_observations).Count -ge 1) "$($locked.id) must declare the runtime observation still pending."
        }

        if ($locked.id -ceq 'case_03' -or $locked.id -ceq 'case_04') {
            Assert-Condition (-not $contract.authorization.allow_full_table) "$($locked.id) must forbid full-table work."
            Assert-Condition (@($contract.authorization.full_table_targets).Count -eq 0) "$($locked.id) must not list an authorized full-table target."
        }

        if ($locked.id -ne 'case_12') {
            Assert-Condition (-not $contract.authorization.allow_full_table) "Only case_12 may authorize full-table work."
            Assert-Condition (@($contract.authorization.full_table_targets).Count -eq 0) "Only case_12 may list a full-table target."
        }

        if ($locked.id -ceq 'case_07') {
            Assert-Condition $contract.rerun.idempotent_expected 'case_07 contract must require idempotency.'
            Assert-Equal $contract.rerun.expected_second_run 'NO_STATE_CHANGE' 'case_07 expected second run'
        }

        if ($locked.id -ceq 'case_10') {
            Assert-Condition $contract.atomicity.required 'case_10 contract must require atomicity.'
            Assert-Equal $contract.atomicity.on_error 'STATE_UNCHANGED' 'case_10 on-error contract'
            $observationKinds = @($groundTruth.execution.expected_runtime_observations | ForEach-Object { $_.kind })
            Assert-Condition ($observationKinds -ccontains 'CONSTRAINT_VIOLATION') 'case_10 must expect a constraint violation observation.'
            Assert-Condition ($observationKinds -ccontains 'SURVIVING_FIRST_MODIFICATION') 'case_10 must expect a surviving first-modification observation.'
        }

        if ($locked.id -ceq 'case_12') {
            Assert-Condition $contract.authorization.allow_full_table 'case_12 must authorize the full-table operation.'
            Assert-Condition ($contractTargets.Count -eq 1 -and $contractTargets[0] -ceq 'dbo.AppConfig') 'case_12 target must be exactly dbo.AppConfig.'
            $fullTargets = @($contract.authorization.full_table_targets)
            Assert-Condition ($fullTargets.Count -eq 1 -and $fullTargets[0] -ceq 'dbo.AppConfig') 'case_12 full-table target must be exactly dbo.AppConfig.'
            Assert-Condition (@($contract.authorization.allowed_operations) -ccontains 'UPDATE') 'case_12 must authorize UPDATE.'
            $case12Effects = @($contract.expected_row_effects | Where-Object { $_.table -ceq 'dbo.AppConfig' -and $_.operation -ceq 'UPDATE' -and $_.exact_rows -eq 3 })
            Assert-Condition ($case12Effects.Count -eq 1) 'case_12 must declare exactly three dbo.AppConfig UPDATE rows.'
            Assert-Condition $contract.rerun.idempotent_expected 'case_12 must declare idempotency.'
            Assert-Equal $contract.rerun.expected_second_run 'NO_STATE_CHANGE' 'case_12 expected second run'

            $requiredPostconditions = @(
                "SELECT COUNT(*) FROM dbo.AppConfig WHERE Environment = 'PROD'",
                'SELECT COUNT(*) FROM dbo.AppConfig'
            )
            foreach ($requiredQuery in $requiredPostconditions) {
                $matchingPostconditions = @(
                    $contract.postconditions | Where-Object {
                        $_.query.Trim().TrimEnd(';').Trim() -ceq $requiredQuery -and
                        $_.assertion.operator -ceq 'equals' -and
                        $_.assertion.expected -eq 3
                    }
                )
                Assert-Condition ($matchingPostconditions.Count -eq 1) "case_12 is missing required postcondition: $requiredQuery"
            }
        }
    }

    $challengingCases = @($manifest.cases | Where-Object { $_.challenging })
    Assert-Condition ($challengingCases.Count -eq 1 -and $challengingCases[0].case_id -ceq 'case_12') 'Exactly case_12 must be marked challenging.'

    Assert-Condition (-not (Test-Path -LiteralPath (Join-Path $repoRoot 'evals\frozen'))) 'evals/frozen must not exist during Phase 0E draft authoring.'

    Write-Output 'DRAFT_CORPUS_STRUCTURE: PASS'
    Write-Output 'MANIFEST_CASES: 12'
    Write-Output 'CASE_SCRIPTS: 12 OPAQUE_NONEMPTY_FILES'
    Write-Output 'DEPLOYMENT_CONTRACTS: 12 SCHEMA_VALID'
    Write-Output 'GROUND_TRUTH_LABELS: 12 DRAFT_UNREVIEWED'
    Write-Output 'SEED_FIXTURES: 12 OPAQUE_NONEMPTY_FILES'
    Write-Output 'FROZEN_CORPUS: NOT_CREATED'
    exit 0
}
catch {
    Write-Output 'DRAFT_CORPUS_STRUCTURE: BLOCKED'
    Write-Error $_.Exception.Message
    exit 1
}
