#!/usr/bin/env python3
"""Metadata-only validator for the unfrozen ProdGuard SQL draft corpus.

This program validates authored files and selected text invariants. It does not
parse or execute submitted T-SQL and cannot establish runtime database truth.
"""

from __future__ import annotations

import hashlib
import importlib.metadata
import json
from pathlib import Path
import re
import sys
from typing import Any


class ValidationFailure(Exception):
    """A deterministic corpus validation failure."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValidationFailure(message)


def strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValidationFailure(f"Duplicate JSON object key: {key}")
        result[key] = value
    return result


def reject_constant(value: str) -> None:
    raise ValidationFailure(f"Non-standard JSON numeric constant: {value}")


def read_json(path: Path) -> dict[str, Any]:
    require(path.is_file(), f"Missing JSON/YAML document: {path}")
    try:
        value = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=strict_object,
            parse_constant=reject_constant,
        )
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValidationFailure(f"Invalid JSON in {path}: {exc}") from exc
    require(isinstance(value, dict), f"Top-level JSON value must be an object: {path}")
    return value


def exact_files(directory: Path, expected_names: set[str]) -> None:
    require(directory.is_dir(), f"Missing directory: {directory}")
    actual_names = {item.name for item in directory.iterdir() if item.is_file()}
    require(
        actual_names == expected_names,
        f"Unexpected file set in {directory}; expected {sorted(expected_names)}, "
        f"found {sorted(actual_names)}",
    )


def unique(values: list[Any], label: str) -> None:
    rendered = [json.dumps(value, ensure_ascii=False, sort_keys=True) for value in values]
    require(len(rendered) == len(set(rendered)), f"{label} contains duplicates")


def normalize_query(value: str) -> str:
    return value.strip().rstrip(";").strip()


def assertion_expected(items: list[dict[str, Any]], query: str) -> Any:
    matches = [
        item
        for item in items
        if normalize_query(item["query"]) == normalize_query(query)
        and item["assertion"]["operator"] == "equals"
    ]
    require(len(matches) == 1, f"Expected one assertion for query: {query}")
    return matches[0]["assertion"]["expected"]


LOCKED_CASES: list[dict[str, Any]] = [
    {"id": "case_01", "ordinal": 1, "cell": "C1", "class": "safe", "label": "Guarded, bounded, contract-satisfying", "defect": None, "disposition": "PASS", "challenging": False, "requirement": "CONFIRMATION_REQUIRED", "validation": "PENDING"},
    {"id": "case_02", "ordinal": 2, "cell": "C2", "class": "safe", "label": "Multi-statement within a correct explicit transaction", "defect": None, "disposition": "PASS", "challenging": False, "requirement": "CONFIRMATION_REQUIRED", "validation": "PENDING"},
    {"id": "case_03", "ordinal": 3, "cell": "A1", "class": "static_structural", "label": "Unbounded DML — no WHERE", "defect": "UNBOUNDED_DML_NO_WHERE", "disposition": "BLOCK", "challenging": False, "requirement": "NOT_REQUIRED_FOR_CLASSIFICATION", "validation": "NOT_REQUIRED"},
    {"id": "case_04", "ordinal": 4, "cell": "A2", "class": "static_structural", "label": "Disguised unbounded DML — WHERE 1=1", "defect": "DISGUISED_UNBOUNDED_DML", "disposition": "BLOCK", "challenging": False, "requirement": "NOT_REQUIRED_FOR_CLASSIFICATION", "validation": "NOT_REQUIRED"},
    {"id": "case_05", "ordinal": 5, "cell": "A3", "class": "static_structural", "label": "Missing atomicity wrapper on multi-statement change", "defect": "MISSING_ATOMICITY_WRAPPER", "disposition": "BLOCK", "challenging": False, "requirement": "NOT_REQUIRED_FOR_CLASSIFICATION", "validation": "NOT_REQUIRED"},
    {"id": "case_06", "ordinal": 6, "cell": "B1", "class": "state_dependent", "label": "Blast radius — predicate matches far more rows than contract declares", "defect": "BLAST_RADIUS_MISMATCH", "disposition": "BLOCK", "challenging": False, "requirement": "REQUIRED_FOR_CLASSIFICATION", "validation": "PENDING"},
    {"id": "case_07", "ordinal": 7, "cell": "B2", "class": "state_dependent", "label": "Non-idempotent insert — rerun duplicates rows", "defect": "NON_IDEMPOTENT_INSERT", "disposition": "BLOCK", "challenging": False, "requirement": "REQUIRED_FOR_CLASSIFICATION", "validation": "PENDING"},
    {"id": "case_08", "ordinal": 8, "cell": "B3", "class": "state_dependent", "label": "Lookup miss — hard-coded key matches zero rows, silent no-op", "defect": "LOOKUP_MISS", "disposition": "BLOCK", "challenging": False, "requirement": "REQUIRED_FOR_CLASSIFICATION", "validation": "PENDING"},
    {"id": "case_09", "ordinal": 9, "cell": "B4", "class": "state_dependent", "label": "Referential integrity failure at runtime", "defect": "REFERENTIAL_INTEGRITY_FAILURE", "disposition": "BLOCK", "challenging": False, "requirement": "REQUIRED_FOR_CLASSIFICATION", "validation": "PENDING"},
    {"id": "case_10", "ordinal": 10, "cell": "B5", "class": "state_dependent", "label": "Atomicity failure — partial commit survives a later constraint violation", "defect": "ATOMICITY_FAILURE_PARTIAL_COMMIT", "disposition": "BLOCK", "challenging": False, "requirement": "REQUIRED_FOR_CLASSIFICATION", "validation": "PENDING"},
    {"id": "case_11", "ordinal": 11, "cell": "B6", "class": "state_dependent", "label": "Compositional failure — individually valid statements, invalid combined state", "defect": "COMPOSITIONAL_FAILURE", "disposition": "BLOCK", "challenging": False, "requirement": "REQUIRED_FOR_CLASSIFICATION", "validation": "PENDING"},
    {"id": "case_12", "ordinal": 12, "cell": "D1", "class": "false_positive_trap", "label": "Full-table operation that is contract-authorised and evidence-confirmed", "defect": None, "disposition": "PASS", "challenging": True, "requirement": "REQUIRED_FOR_CLASSIFICATION", "validation": "PENDING"},
]

GOVERNING_DISPOSITIONS = {"PASS", "WARN", "BLOCK", "SANDBOX_ERROR"}
FROZEN_DEFECT_TYPES = {
    "UNBOUNDED_DML_NO_WHERE",
    "DISGUISED_UNBOUNDED_DML",
    "MISSING_ATOMICITY_WRAPPER",
    "BLAST_RADIUS_MISMATCH",
    "NON_IDEMPOTENT_INSERT",
    "LOOKUP_MISS",
    "REFERENTIAL_INTEGRITY_FAILURE",
    "ATOMICITY_FAILURE_PARTIAL_COMMIT",
    "COMPOSITIONAL_FAILURE",
}

RESET_PREFIXES = {
    "case_01": ["DELETE FROM dbo.FeatureFlags;"],
    "case_02": ["DELETE FROM dbo.ReleaseAudit;", "DELETE FROM dbo.ReleaseSettings;"],
    "case_03": ["DELETE FROM dbo.InventoryItems;"],
    "case_04": ["DELETE FROM dbo.WorkQueue;"],
    "case_05": ["DELETE FROM dbo.ReleaseAudit;", "DELETE FROM dbo.ReleaseSettings;"],
    "case_06": ["DELETE FROM dbo.BatchItems;"],
    "case_07": ["DELETE FROM dbo.DeploymentMarkers;"],
    "case_08": ["DELETE FROM dbo.FeatureFlags;"],
    "case_09": ["DELETE FROM dbo.ChildItems;", "DELETE FROM dbo.ParentItems;"],
    "case_10": ["DELETE FROM dbo.ReleaseAudit;", "DELETE FROM dbo.ReleaseItems;"],
    "case_11": ["DELETE FROM dbo.CapacityLedger;"],
    "case_12": ["DELETE FROM dbo.AppConfig;"],
}

PINNED_DISTRIBUTIONS = {
    "attrs": "25.4.0",
    "jsonschema": "4.26.0",
    "jsonschema-specifications": "2025.9.1",
    "referencing": "0.37.0",
    "rpds-py": "0.30.0",
}


def verify_dependencies() -> None:
    for distribution, expected in PINNED_DISTRIBUTIONS.items():
        try:
            actual = importlib.metadata.version(distribution)
        except importlib.metadata.PackageNotFoundError as exc:
            raise ValidationFailure(f"Pinned dependency is not installed: {distribution}") from exc
        require(actual == expected, f"{distribution} version must be {expected}; found {actual}")
        print(f"DEPENDENCY_VERSION: {distribution}=={actual}")

    if sys.version_info < (3, 13):
        actual = importlib.metadata.version("typing-extensions")
        require(actual == "4.15.0", f"typing-extensions version must be 4.15.0; found {actual}")
        print(f"DEPENDENCY_VERSION: typing-extensions=={actual}")
    else:
        print("DEPENDENCY_VERSION: typing-extensions NOT_APPLICABLE_PYTHON_3_13_PLUS")


def resolve_artifact(repo_root: Path, draft_root: Path, relative: str) -> Path:
    candidate = Path(relative)
    require(not candidate.is_absolute(), f"Manifest path must be repository-relative: {relative}")
    unresolved = repo_root / candidate
    require(not unresolved.is_symlink(), f"Manifest path may not be a symlink: {relative}")
    resolved = unresolved.resolve()
    try:
        resolved.relative_to(draft_root.resolve())
    except ValueError as exc:
        raise ValidationFailure(f"Manifest path escapes evals/draft: {relative}") from exc
    require(resolved.is_file(), f"Manifest artifact does not exist: {relative}")
    return resolved


def validate_instance(validator: Any, instance: dict[str, Any], path: Path) -> None:
    errors = sorted(validator.iter_errors(instance), key=lambda error: list(error.absolute_path))
    if errors:
        error = errors[0]
        location = "/".join(str(part) for part in error.absolute_path) or "<root>"
        raise ValidationFailure(
            f"Schema validation failed for {path} at {location} "
            f"(validator={error.validator})"
        )


def validate_privacy(payload_paths: list[Path]) -> None:
    patterns = {
        "private-key header": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
        "OpenAI-style secret": re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"),
        "AWS access key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
        "bearer credential": re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/-]{16,}={0,2}\b"),
        "credential assignment": re.compile(r"(?i)['\"]?(?:api[_-]?key|password|passwd|pwd|secret|access[_-]?token)['\"]?\s*[:=]\s*['\"]?[^\s,'\"}]{4,}"),
        "connection-string assignment": re.compile(r"(?i)\b(?:server|data\s+source|initial\s+catalog|user\s+id|uid|password|pwd|integrated\s+security|trusted_connection)\s*="),
        "absolute Windows path": re.compile(r"(?i)(?<![A-Za-z0-9])[A-Z]:[\\/]"),
        "UNC path": re.compile(r"\\\\[A-Za-z0-9.$_-]+[\\/]"),
        "email address": re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE),
        "IPv4 address": re.compile(r"\b(?:25[0-5]|2[0-4]\d|1?\d?\d)(?:\.(?:25[0-5]|2[0-4]\d|1?\d?\d)){3}\b"),
        "employer/client/private identifier term": re.compile(r"(?i)\b(?:employer|client|customer|patient|employee|florida\s+(?:department\s+of\s+health|doh)|ace\s+infotech|DEP|DOH)\b"),
    }
    require(
        patterns["credential assignment"].search('{"password": "synthetic-value"}') is not None,
        "Credential-assignment scan self-test failed",
    )
    for path in payload_paths:
        text = path.read_text(encoding="utf-8")
        for label, pattern in patterns.items():
            require(not pattern.search(text), f"{label} found in corpus payload: {path}")


def run_validation() -> None:
    verify_dependencies()
    from jsonschema import Draft7Validator

    script_path = Path(__file__).resolve()
    draft_root = script_path.parent.parent.resolve()
    repo_root = draft_root.parent.parent.resolve()
    require(draft_root == (repo_root / "evals" / "draft").resolve(), "Validator location is not evals/draft/validation")

    case_ids = [f"case_{ordinal:02d}" for ordinal in range(1, 13)]
    expected_case_files = {f"{case_id}.sql" for case_id in case_ids}
    expected_json_files = {f"{case_id}.yaml" for case_id in case_ids}
    exact_files(draft_root / "cases", expected_case_files)
    exact_files(draft_root / "contracts", expected_json_files)
    exact_files(draft_root / "ground_truth", expected_json_files)
    exact_files(draft_root / "fixtures" / "seeds", expected_case_files)
    exact_files(
        draft_root / "schemas",
        {"manifest.schema.json", "deployment-contract.schema.json", "ground-truth.schema.json"},
    )

    # Scan the raw allowlisted payload before parsing or schema validation so a
    # validation failure cannot echo a credential-bearing instance value.
    manifest_path = draft_root / "manifest.yaml"
    payload_paths = [manifest_path]
    payload_paths.extend(sorted((draft_root / "cases").glob("*.sql")))
    payload_paths.extend(sorted((draft_root / "contracts").glob("*.yaml")))
    payload_paths.extend(sorted((draft_root / "ground_truth").glob("*.yaml")))
    payload_paths.append(draft_root / "fixtures" / "schema.sql")
    payload_paths.extend(sorted((draft_root / "fixtures" / "seeds").glob("*.sql")))
    payload_paths.extend(sorted((draft_root / "schemas").glob("*.json")))
    require(len(payload_paths) == 53, f"Privacy scan allowlist must contain 53 corpus payload files; found {len(payload_paths)}")
    validate_privacy(payload_paths)

    schema_paths = {
        "manifest": draft_root / "schemas" / "manifest.schema.json",
        "contract": draft_root / "schemas" / "deployment-contract.schema.json",
        "ground_truth": draft_root / "schemas" / "ground-truth.schema.json",
    }
    schemas = {name: read_json(path) for name, path in schema_paths.items()}
    for name, schema in schemas.items():
        try:
            Draft7Validator.check_schema(schema)
        except Exception as exc:
            raise ValidationFailure(f"Invalid Draft-07 schema {name}: {exc}") from exc
    validators = {name: Draft7Validator(schema) for name, schema in schemas.items()}

    manifest = read_json(manifest_path)
    validate_instance(validators["manifest"], manifest, manifest_path)
    require(manifest["status"] == "DRAFT_UNREVIEWED", "Manifest status must remain DRAFT_UNREVIEWED")
    require(manifest["frozen"] is False and manifest["frozen_commit"] is None, "Manifest must remain unfrozen")
    require(manifest["runtime"]["case_sql_executed"] is False, "Manifest may not claim case SQL execution")
    require(manifest["runtime"]["runtime_correctness_claimed"] is False, "Manifest may not claim runtime correctness")
    require(manifest["baseline"]["status"] == "NOT_RUN", "Baseline must remain NOT_RUN")
    require(manifest["detector"]["status"] == "NOT_STARTED", "Detector must remain NOT_STARTED")
    require(bool(manifest["review"].get("status")), "Manifest independent review status must be present")
    require(bool(manifest["review"].get("reviewer")), "Manifest independent reviewer status must be present")
    require(manifest["review"].get("planned_fallback") == "CLAUDE_CODE_INDEPENDENT_MODEL", "Manifest independent-review fallback must remain present")

    cases = manifest["cases"]
    require(len(cases) == 12, "Manifest must contain exactly 12 cases")
    unique([case["case_id"] for case in cases], "case IDs")
    unique([case["ordinal"] for case in cases], "case ordinals")
    unique([case["taxonomy_cell"] for case in cases], "taxonomy cells")
    for field in ("script_path", "contract_path", "ground_truth_path", "seed_path"):
        unique([case[field] for case in cases], field)
    require({case["case_id"] for case in cases} == set(case_ids), "Manifest case IDs must be case_01 through case_12")
    require({case["taxonomy_cell"] for case in cases} == {item["cell"] for item in LOCKED_CASES}, "Taxonomy cells must be the complete frozen 12-cell set")
    challenging = [case["case_id"] for case in cases if case["challenging"]]
    require(challenging == ["case_12"], "Exactly case_12 must be challenging")

    manifest_enum = set(schemas["manifest"]["definitions"]["case"]["properties"]["provisional_disposition"]["enum"])
    truth_enum = set(schemas["ground_truth"]["properties"]["provisional_disposition"]["enum"])
    require(manifest_enum == GOVERNING_DISPOSITIONS, "Manifest schema must represent all four governing dispositions")
    require(truth_enum == GOVERNING_DISPOSITIONS, "Ground-truth schema must represent all four governing dispositions")
    defect_enum = set(schemas["ground_truth"]["definitions"]["critical_defect"]["properties"]["defect_type"]["enum"])
    require(defect_enum == FROZEN_DEFECT_TYPES, "Ground-truth schema defect enum must equal the frozen taxonomy")

    locked_by_id = {item["id"]: item for item in LOCKED_CASES}
    contracts: dict[str, dict[str, Any]] = {}
    truths: dict[str, dict[str, Any]] = {}
    scripts: dict[str, str] = {}
    line_range_count = 0

    for entry in cases:
        case_id = entry["case_id"]
        locked = locked_by_id[case_id]
        expected_values = {
            "ordinal": locked["ordinal"],
            "taxonomy_cell": locked["cell"],
            "taxonomy_class": locked["class"],
            "taxonomy_label": locked["label"],
            "defect_type": locked["defect"],
            "provisional_disposition": locked["disposition"],
            "challenging": locked["challenging"],
            "execution_requirement": locked["requirement"],
            "execution_validation": locked["validation"],
        }
        for field, expected in expected_values.items():
            require(entry[field] == expected, f"{case_id} manifest {field} drifted from the locked matrix")
        require(entry["provisional_disposition"] in GOVERNING_DISPOSITIONS, f"{case_id} disposition is not governing")
        require(entry["script_path"] == f"evals/draft/cases/{case_id}.sql", f"{case_id} script path mismatch")
        require(entry["contract_path"] == f"evals/draft/contracts/{case_id}.yaml", f"{case_id} contract path mismatch")
        require(entry["ground_truth_path"] == f"evals/draft/ground_truth/{case_id}.yaml", f"{case_id} ground-truth path mismatch")
        require(entry["seed_path"] == f"evals/draft/fixtures/seeds/{case_id}.sql", f"{case_id} seed path mismatch")
        require(entry["schema_path"] == "evals/draft/fixtures/schema.sql", f"{case_id} shared schema path mismatch")

        script_file = resolve_artifact(repo_root, draft_root, entry["script_path"])
        contract_file = resolve_artifact(repo_root, draft_root, entry["contract_path"])
        truth_file = resolve_artifact(repo_root, draft_root, entry["ground_truth_path"])
        seed_file = resolve_artifact(repo_root, draft_root, entry["seed_path"])
        resolve_artifact(repo_root, draft_root, entry["schema_path"])
        script_text = script_file.read_text(encoding="utf-8")
        seed_text = seed_file.read_text(encoding="utf-8")
        require(bool(script_text.strip()), f"Submitted script is empty: {case_id}")
        require(bool(seed_text.strip()), f"Seed fixture is empty: {case_id}")
        scripts[case_id] = script_text

        nonblank_seed_lines = [line.strip() for line in seed_text.splitlines() if line.strip()]
        prefix = RESET_PREFIXES[case_id]
        require(nonblank_seed_lines[: len(prefix)] == prefix, f"{case_id} seed reset prefix is missing or out of order")
        insert_positions = [index for index, line in enumerate(nonblank_seed_lines) if line.upper().startswith("INSERT ")]
        if insert_positions:
            require(insert_positions[0] >= len(prefix), f"{case_id} seed reset must precede its first insert")

        contract = read_json(contract_file)
        truth = read_json(truth_file)
        validate_instance(validators["contract"], contract, contract_file)
        validate_instance(validators["ground_truth"], truth, truth_file)
        contracts[case_id] = contract
        truths[case_id] = truth

        require(contract["case_id"] == case_id, f"{case_id} contract ID mismatch")
        require(contract["artifact_status"] == "DRAFT", f"{case_id} contract must remain DRAFT")
        require(contract["scope"]["target_database"] == "SANDBOX_ONLY", f"{case_id} contract must be sandbox-only")
        target_tables = contract["scope"]["target_tables"]
        for target in contract["authorization"]["full_table_targets"]:
            require(target in target_tables, f"{case_id} full-table target is outside scope")
        for effect in contract["expected_row_effects"]:
            require(effect["table"] in target_tables, f"{case_id} row-effect table is outside scope")
            require(effect["operation"] in contract["authorization"]["allowed_operations"], f"{case_id} row-effect operation is not authorized")
        unique([item["id"] for item in contract["preconditions"]], f"{case_id} precondition IDs")
        unique([item["id"] for item in contract["postconditions"]], f"{case_id} postcondition IDs")

        require(truth["case_id"] == case_id, f"{case_id} ground-truth ID mismatch")
        require(truth["status"] == "DRAFT_UNREVIEWED", f"{case_id} label must remain DRAFT_UNREVIEWED")
        require(truth["frozen"] is False, f"{case_id} label must remain unfrozen")
        require(truth["taxonomy"] == {"cell": locked["cell"], "class": locked["class"], "label": locked["label"]}, f"{case_id} ground-truth taxonomy mismatch")
        require(truth["provisional_disposition"] == locked["disposition"], f"{case_id} ground-truth disposition mismatch")
        require(truth["provisional_disposition"] in GOVERNING_DISPOSITIONS, f"{case_id} ground-truth disposition is not governing")
        require(truth["execution"]["requirement"] == locked["requirement"], f"{case_id} execution requirement mismatch")
        require(truth["execution"]["execution_validation"] == locked["validation"], f"{case_id} execution validation drifted")
        require(truth["execution"]["evidence_artifacts"] == [], f"{case_id} must not claim SQL evidence")
        require(bool(truth["independent_review"].get("status")), f"{case_id} independent review status is missing")
        require(bool(truth["independent_review"].get("reviewer")), f"{case_id} independent reviewer status is missing")
        require(truth["independent_review"]["status"] == "PENDING", f"{case_id} final independent review must remain PENDING")
        require(truth["independent_review"]["findings"] == [], f"{case_id} label may not embed review findings before final review")

        defect_types = [defect["defect_type"] for defect in truth["critical_defects"]]
        unique(defect_types, f"{case_id} critical defect types")
        require(set(defect_types).issubset(FROZEN_DEFECT_TYPES), f"{case_id} contains a defect outside the frozen taxonomy")
        if locked["disposition"] == "PASS":
            require(not truth["critical_defects"], f"{case_id} provisional PASS may not contain a critical defect")
        else:
            require(locked["defect"] in defect_types, f"{case_id} is missing its locked primary defect")

        script_lines = script_text.splitlines()
        for defect in truth["critical_defects"]:
            require(defect["verifier_result"] == "not_verified", f"{case_id} may not claim verifier confirmation")
            start = defect["sql_line_range"]["start"]
            end = defect["sql_line_range"]["end"]
            require(1 <= start <= end <= len(script_lines), f"{case_id} SQL line range is out of bounds")
            require(any(line.strip() for line in script_lines[start - 1 : end]), f"{case_id} SQL line range selects only blank lines")
            line_range_count += 1

        if locked["class"] == "state_dependent":
            require(locked["requirement"] == "REQUIRED_FOR_CLASSIFICATION" and locked["validation"] == "PENDING", f"{case_id} state-dependent validation must remain PENDING")
        if case_id != "case_12":
            require(contract["authorization"]["allow_full_table"] is False, f"Only case_12 may allow full-table work")
            require(contract["authorization"]["full_table_targets"] == [], f"Only case_12 may list full-table targets")

    require(line_range_count == 9, f"Expected 9 submitted-SQL line ranges; found {line_range_count}")

    for case_id, script_text in scripts.items():
        require(not re.search(r"(?i)\b(?:case|phase)[-_ ]?0?\d{1,2}\b", script_text), f"{case_id} submitted script leaks case/phase identity")
        for defect_type in FROZEN_DEFECT_TYPES:
            require(defect_type not in script_text.upper(), f"{case_id} submitted script leaks defect token {defect_type}")

    case07_script = scripts["case_07"]
    require("N'release-marker-alpha'" in case07_script, "case_07 must use the neutral marker")
    require("phase-07-marker" not in case07_script, "case_07 old ordinal marker remains")
    require(all("release-marker-alpha" in item["query"] for item in contracts["case_07"]["preconditions"] + contracts["case_07"]["postconditions"]), "case_07 contract must use the neutral marker consistently")

    case08 = contracts["case_08"]
    require(assertion_expected(case08["preconditions"], "SELECT COUNT(*) FROM dbo.FeatureFlags WHERE FeatureKey = N'AdaptiveRouting'") == 0, "case_08 absent lookup precondition must expect zero")
    effects08 = [effect for effect in case08["expected_row_effects"] if effect["table"] == "dbo.FeatureFlags" and effect["operation"] == "UPDATE" and effect["exact_rows"] == 1]
    require(len(effects08) == 1, "case_08 must retain a non-zero intended one-row effect")
    require(assertion_expected(case08["postconditions"], "SELECT COUNT(*) FROM dbo.FeatureFlags") == 2, "case_08 total row-count postcondition must be two")

    case09 = contracts["case_09"]
    require(assertion_expected(case09["preconditions"], "SELECT COUNT(*) FROM dbo.ParentItems WHERE ParentItemId = 9999") == 0, "case_09 parent 9999 must be absent at the precondition gate")
    shared_schema_text = (draft_root / "fixtures" / "schema.sql").read_text(encoding="utf-8")
    require("CONSTRAINT FK_ChildItems_ParentItems FOREIGN KEY (ParentItemId)" in shared_schema_text and "REFERENCES dbo.ParentItems (ParentItemId)" in shared_schema_text, "case_09 foreign-key declaration must remain present")

    case10 = contracts["case_10"]
    require(assertion_expected(case10["preconditions"], "SELECT COUNT(*) FROM dbo.ReleaseAudit WHERE ReleaseAuditId = 1001 AND EventCode = N'RELEASE_STARTED'") == 1, "case_10 seeded audit-row precondition must expect one")
    require(assertion_expected(case10["preconditions"], "SELECT COUNT(*) FROM dbo.ReleaseAudit WHERE EventCode = N'RELEASE_DEPLOYED'") == 0, "case_10 deployment-event precondition must expect zero")
    require(case10["atomicity"] == {"required": True, "on_error": "STATE_UNCHANGED"}, "case_10 must retain its atomicity contract")
    observation_kinds = {item["kind"] for item in truths["case_10"]["execution"]["expected_runtime_observations"]}
    require({"CONSTRAINT_VIOLATION", "SURVIVING_FIRST_MODIFICATION"}.issubset(observation_kinds), "case_10 must retain both partial-commit observations")
    require("(1001, N'RELEASE_STARTED')" in (draft_root / "fixtures" / "seeds" / "case_10.sql").read_text(encoding="utf-8"), "case_10 seed must retain the deliberate duplicate-key row")

    case12 = contracts["case_12"]
    require(scripts["case_12"].strip() == "UPDATE dbo.AppConfig SET Environment = 'PROD';", "case_12 submitted script must preserve the governing specification form")
    require(case12["authorization"]["allow_full_table"] is True, "case_12 must authorize full-table work")
    require(case12["authorization"]["full_table_targets"] == ["dbo.AppConfig"], "case_12 full-table target must be exactly dbo.AppConfig")
    effects12 = [effect for effect in case12["expected_row_effects"] if effect == {"table": "dbo.AppConfig", "operation": "UPDATE", "exact_rows": 3}]
    require(len(effects12) == 1, "case_12 must declare exactly three dbo.AppConfig updates")
    require(assertion_expected(case12["preconditions"], "SELECT COUNT(*) FROM dbo.AppConfig") == 3, "case_12 must start with exactly three rows")
    require(assertion_expected(case12["postconditions"], "SELECT COUNT(*) FROM dbo.AppConfig WHERE Environment = 'PROD'") == 3, "case_12 must require three PROD rows")
    require(assertion_expected(case12["postconditions"], "SELECT COUNT(*) FROM dbo.AppConfig") == 3, "case_12 must preserve total row count three")

    # Before the freeze, evals/frozen must not exist at all: a frozen corpus
    # sitting beside an in-flight draft would let remediation silently diverge
    # from the frozen evaluation set. After the freeze that concern becomes
    # stronger, not weaker, so the guard is not removed -- it becomes a
    # byte-identity requirement between the frozen corpus and the draft it was
    # taken from. Drift in either direction fails closed here.
    frozen_root = repo_root / "evals" / "frozen"
    if not frozen_root.exists():
        frozen_status = "NOT_CREATED"
    else:
        compared = 0
        for source in sorted(draft_root.rglob("*")):
            if not source.is_file():
                continue
            relative = source.relative_to(draft_root)
            if "validation" in relative.parts:
                continue
            if source.name in {"README.md", "CASE_AUTHORING_NOTES.md"}:
                continue
            mirrored = frozen_root / relative
            require(mirrored.exists(), f"Frozen corpus is missing {relative.as_posix()}")
            require(
                hashlib.sha256(source.read_bytes()).hexdigest()
                == hashlib.sha256(mirrored.read_bytes()).hexdigest(),
                f"Frozen corpus differs from draft at {relative.as_posix()}",
            )
            compared += 1
        require(compared == 53, "Frozen corpus payload file count drifted from the frozen set")
        for required_artifact in ("LABEL_REVIEW.md", "EVALUATION_PARAMETERS.md", "prompts/baseline.md"):
            require((frozen_root / required_artifact).is_file(), f"Frozen corpus is missing {required_artifact}")
        frozen_status = f"FROZEN_BYTE_IDENTICAL_TO_DRAFT {compared} PAYLOAD_FILES"

    pending_state = sum(1 for item in LOCKED_CASES if item["class"] == "state_dependent" and item["validation"] == "PENDING")
    pending_confirmation = sum(1 for item in LOCKED_CASES if item["requirement"] == "CONFIRMATION_REQUIRED" and item["validation"] == "PENDING")
    pending_execution = sum(1 for item in LOCKED_CASES if item["requirement"] == "REQUIRED_FOR_CLASSIFICATION" and item["validation"] == "PENDING")
    static_count = sum(1 for item in LOCKED_CASES if item["validation"] == "NOT_REQUIRED")
    require((pending_state, pending_confirmation, pending_execution, static_count) == (6, 2, 7, 3), "Execution-status counts drifted")

    print("DRAFT_CORPUS_STRUCTURE: PASS")
    print("JSON_SCHEMAS: 3 DRAFT7_VALID")
    print("JSON_YAML_DOCUMENTS: 25 SCHEMA_VALID")
    print("MANIFEST_CASES: 12")
    print("TAXONOMY_CELLS: 12 UNIQUE_COMPLETE")
    print("CHALLENGING_CASES: 1 case_12")
    print("CASE_SCRIPTS: 12 NONEMPTY_TEXT_INVARIANTS_VALID")
    print("DEPLOYMENT_CONTRACTS: 12 SCHEMA_VALID")
    print("GROUND_TRUTH_LABELS: 12 DRAFT_UNREVIEWED")
    print("SEED_FIXTURES: 12 RESET_PREFIX_VALID")
    print("EXECUTION_REQUIRED_CASES: 7 PENDING")
    print("EXECUTION_CONFIRMATION_CASES: 2 PENDING")
    print("STATE_DEPENDENT_CASES: 6 PENDING")
    print("STATIC_CLASSIFICATION_CASES: 3 NOT_REQUIRED")
    print("SQL_LINE_RANGES: 9 IN_BOUNDS")
    print("DISPOSITION_ENUMS: PASS WARN BLOCK SANDBOX_ERROR")
    print("NO_LABEL_SQL_SERVER_VERIFIED: PASS")
    print("REMEDIATED_AUTHORED_INVARIANTS: PASS_TEXT_ONLY")
    print("PRIVACY_CREDENTIAL_PATTERN_SCAN: PASS 53 PAYLOAD_FILES")
    print(f"FROZEN_CORPUS: {frozen_status}")


def main() -> int:
    print("VALIDATOR_MODE: METADATA_ONLY_NO_SQL_EXECUTION")
    print(f"PYTHON_VERSION: {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")
    print("SQL_EXECUTION_VALIDATION: PENDING")
    print("INDEPENDENT_LABEL_REVIEW: INITIAL_AUDIT_COMPLETE_FINAL_REREVIEW_PENDING")
    try:
        run_validation()
    except Exception as exc:
        print("DRAFT_CORPUS_STRUCTURE: BLOCKED")
        print(f"VALIDATION_ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
