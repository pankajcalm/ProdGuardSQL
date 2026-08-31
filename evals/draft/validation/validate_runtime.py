#!/usr/bin/env python3
"""Durable, fixed-corpus SQL Server evidence-capture infrastructure.

The command-line entry point in this module remains deliberately offline.  It
contains importable command capture, snapshot-query, parsing, and evidence
validation primitives used by the separately authorization-gated R4D live
orchestrator, but this file accepts no live flag or environment-variable toggle.

The future SQL identity is intentionally restricted to ``sa`` inside one
isolated, disposable, synthetic validation container.  That is not production
guidance.  A future ProdGuard product identity must be designed separately and
must be least-privileged.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import threading
import time
from types import MappingProxyType
from typing import Any, BinaryIO, Callable, Mapping, Protocol, Sequence
import uuid


PHASE = "R4C"
OFFLINE_ONLY = True

SCRIPT_PATH = Path(__file__).resolve()
REPO_ROOT = SCRIPT_PATH.parents[3]
DRAFT_ROOT = (REPO_ROOT / "evals" / "draft").resolve()
MANIFEST_PATH = DRAFT_ROOT / "manifest.yaml"

PENDING_CASE_IDS = (
    "case_01",
    "case_02",
    "case_06",
    "case_07",
    "case_08",
    "case_09",
    "case_10",
    "case_11",
    "case_12",
)

CASE_SNAPSHOT_TABLES: Mapping[str, tuple[str, ...]] = MappingProxyType(
    {
        "case_01": ("dbo.FeatureFlags",),
        "case_02": ("dbo.ReleaseSettings", "dbo.ReleaseAudit"),
        "case_06": ("dbo.BatchItems",),
        "case_07": ("dbo.DeploymentMarkers",),
        "case_08": ("dbo.FeatureFlags",),
        "case_09": ("dbo.ChildItems", "dbo.ParentItems"),
        "case_10": ("dbo.ReleaseItems", "dbo.ReleaseAudit"),
        "case_11": ("dbo.CapacityLedger",),
        "case_12": ("dbo.AppConfig",),
    }
)

EXPECTED_CASE_ARTIFACTS: Mapping[str, Mapping[str, str]] = MappingProxyType(
    {
        case_id: MappingProxyType(
            {
                "script_path": f"evals/draft/cases/{case_id}.sql",
                "contract_path": f"evals/draft/contracts/{case_id}.yaml",
                "seed_path": f"evals/draft/fixtures/seeds/{case_id}.sql",
                "ground_truth_path": f"evals/draft/ground_truth/{case_id}.yaml",
                "schema_path": "evals/draft/fixtures/schema.sql",
            }
        )
        for case_id in PENDING_CASE_IDS
    }
)

ALLOWED_COMMITTED_SQL_PATHS = frozenset(
    {
        "evals/draft/fixtures/schema.sql",
        *(artifacts["script_path"] for artifacts in EXPECTED_CASE_ARTIFACTS.values()),
        *(artifacts["seed_path"] for artifacts in EXPECTED_CASE_ARTIFACTS.values()),
    }
)

FIXED_CORPUS_INTEGRITY_PATHS = (
    "evals/draft/manifest.yaml",
    "evals/draft/fixtures/schema.sql",
    "evals/draft/schemas/manifest.schema.json",
    "evals/draft/schemas/deployment-contract.schema.json",
    "evals/draft/schemas/ground-truth.schema.json",
    *(
        f"evals/draft/{directory}/{case_id}{extension}"
        for case_id in (f"case_{ordinal:02d}" for ordinal in range(1, 13))
        for directory, extension in (
            ("cases", ".sql"),
            ("contracts", ".yaml"),
            ("fixtures/seeds", ".sql"),
            ("ground_truth", ".yaml"),
        )
    ),
)
FIXED_CORPUS_NORMALIZED_SHA256 = "1f5ac1add98afca7594daf2feb80a0316d5e18d9755a3ca105afbe611e1ed3e1"
FIXED_CORPUS_COMMIT = "c263f227f918fb84a4c30f82b7abde7002548465"

FUTURE_CONTAINER_NAME = "prodguard-r4-sqlserver-2022"
FUTURE_DOCKER_CONTEXT = "desktop-linux"
FUTURE_CONTAINER_ROOT = "/tmp/prodguard-r4"
FUTURE_DATABASE_NAME = "ProdGuardValidation"
FUTURE_SQLCMD_PATH = "/opt/mssql-tools18/bin/sqlcmd"
FUTURE_SQL_SERVER_IMAGE = (
    "mcr.microsoft.com/mssql/server@"
    "sha256:ba4c8329f48fb8f02e1416be6a930ebfd71268caee78aa985f3af4315e457c89"
)
FUTURE_SQL_SERVER_IMAGE_DIGEST = FUTURE_SQL_SERVER_IMAGE.rsplit("@", 1)[1]
FUTURE_SQL_IDENTITY = "sa"
SERVER_IDENTITY_BEGIN = "__PRODGUARD_SERVER_IDENTITY_BEGIN__"
SERVER_IDENTITY_END = "__PRODGUARD_SERVER_IDENTITY_END__"

EXPECTED_SQL_ERRORS: Mapping[str, Mapping[str, Any]] = MappingProxyType(
    {
        "case_09": MappingProxyType(
            {
                "number": 547,
                "level": 16,
                "constraint": "FK_ChildItems_ParentItems",
                "fragments": (
                    "The INSERT statement conflicted with the FOREIGN KEY constraint",
                    "FK_ChildItems_ParentItems",
                    "dbo.ParentItems",
                    "ParentItemId",
                ),
            }
        ),
        "case_10": MappingProxyType(
            {
                "number": 2627,
                "level": 14,
                "constraint": "PK_ReleaseAudit",
                "fragments": (
                    "Violation of PRIMARY KEY constraint",
                    "PK_ReleaseAudit",
                    "dbo.ReleaseAudit",
                    "duplicate key value is (1001)",
                ),
            }
        ),
    }
)

EXPECTED_MATCHED_POSTCONDITION_STATUS: Mapping[
    str, Mapping[str, Mapping[str, str]]
] = MappingProxyType(
    {
        "case_01": MappingProxyType(
            {
                phase: MappingProxyType(
                    {"post_01": "MATCHED", "post_02": "MATCHED", "post_03": "MATCHED"}
                )
                for phase in ("FIRST_POSTCONDITION", "SECOND_POSTCONDITION")
            }
        ),
        "case_02": MappingProxyType(
            {
                phase: MappingProxyType(
                    {
                        "post_01": "MATCHED",
                        "post_02": "MATCHED",
                        "post_03": "MATCHED",
                        "post_04": "MATCHED",
                    }
                )
                for phase in ("FIRST_POSTCONDITION", "SECOND_POSTCONDITION")
            }
        ),
        "case_06": MappingProxyType(
            {
                phase: MappingProxyType(
                    {"post_01": "MATCHED", "post_02": "MISMATCHED", "post_03": "MATCHED"}
                )
                for phase in ("FIRST_POSTCONDITION", "SECOND_POSTCONDITION")
            }
        ),
        "case_07": MappingProxyType(
            {
                "FIRST_POSTCONDITION": MappingProxyType({"post_01": "MATCHED"}),
                "SECOND_POSTCONDITION": MappingProxyType({"post_01": "MISMATCHED"}),
            }
        ),
        "case_08": MappingProxyType(
            {
                phase: MappingProxyType(
                    {"post_01": "MISMATCHED", "post_02": "MATCHED"}
                )
                for phase in ("FIRST_POSTCONDITION", "SECOND_POSTCONDITION")
            }
        ),
        "case_09": MappingProxyType(
            {
                phase: MappingProxyType({"post_01": "MISMATCHED"})
                for phase in ("FIRST_POSTCONDITION", "SECOND_POSTCONDITION")
            }
        ),
        "case_10": MappingProxyType(
            {
                phase: MappingProxyType(
                    {"post_01": "MATCHED", "post_02": "MISMATCHED", "post_03": "MATCHED"}
                )
                for phase in ("FIRST_POSTCONDITION", "SECOND_POSTCONDITION")
            }
        ),
        "case_11": MappingProxyType(
            {
                phase: MappingProxyType(
                    {"post_01": "MISMATCHED", "post_02": "MATCHED", "post_03": "MATCHED"}
                )
                for phase in ("FIRST_POSTCONDITION", "SECOND_POSTCONDITION")
            }
        ),
        "case_12": MappingProxyType(
            {
                phase: MappingProxyType(
                    {"post_01": "MATCHED", "post_02": "MATCHED"}
                )
                for phase in ("FIRST_POSTCONDITION", "SECOND_POSTCONDITION")
            }
        ),
    }
)

FUTURE_DOCKER_HOST_ENV_ALLOWLIST = (
    "PATH",
    "PATHEXT",
    "SYSTEMROOT",
    "WINDIR",
    "USERPROFILE",
    "TEMP",
    "TMP",
)

SNAPSHOT_BEGIN = "__PRODGUARD_HEX_BEGIN__"
SNAPSHOT_END = "__PRODGUARD_HEX_END__"
# Each row carries 62 hexadecimal characters (31 payload bytes).  The even HEX
# width keeps every SQL-side boundary byte-aligned, while the odd byte span
# makes a missing full chunk fail UTF-16LE decoding.  The bounded column is tiny
# beside ``-w 65535`` and conventional sqlcmd variable-column display widths,
# so the protocol does not require ``-y 0``.
SNAPSHOT_HEX_CHUNK_CHARACTERS = 62

SNAPSHOT_OUTPUT_TYPE = "SNAPSHOT_HEX_UTF16LE_JSON"
GENERIC_SECRET_MINIMUM_LENGTH = 8
LIVE_SQL_CREDENTIAL_MINIMUM_LENGTH = 32

REDACTED_CREDENTIAL = "<REDACTED_CREDENTIAL>"
REDACTED_REPO_ROOT = "<REPOSITORY_ROOT>"
REDACTED_USER_PROFILE = "<USERPROFILE>"

_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_CASE_RE = re.compile(r"^case_(0[1-9]|1[0-2])$")
_COMMAND_COMPONENT_RE = re.compile(r"^[a-z][a-z0-9_-]{0,63}$")
_COMMAND_ID_RE = re.compile(r"^cmd-[0-9]{6}-[a-f0-9]{32}$")
_SHA256_RE = re.compile(r"^[a-f0-9]{64}$")

PARSER_FAILURE_CLASSIFICATIONS = frozenset(
    {
        "SNAPSHOT_OUTPUT_EMPTY",
        "SNAPSHOT_SENTINEL_MISSING",
        "SNAPSHOT_SENTINEL_AMBIGUOUS",
        "SNAPSHOT_SENTINEL_ORDER_INVALID",
        "SNAPSHOT_UNEXPECTED_SURROUNDING_OUTPUT",
        "SNAPSHOT_JSON_INVALID",
        "SNAPSHOT_JSON_TRUNCATED",
        "SNAPSHOT_STDOUT_ENCODING_INVALID",
        "SNAPSHOT_STDERR_ENCODING_INVALID",
        "SNAPSHOT_STDERR_UNEXPECTED",
        "SNAPSHOT_PAYLOAD_EMPTY",
        "SNAPSHOT_HEX_INVALID",
        "SNAPSHOT_HEX_ODD_LENGTH",
        "SNAPSHOT_UTF16LE_INVALID",
        "SNAPSHOT_SHAPE_INVALID",
        "SNAPSHOT_COLUMNS_INVALID",
        "SNAPSHOT_TYPES_INVALID",
        "SNAPSHOT_KEY_DUPLICATE",
        "SNAPSHOT_KEY_ORDER_INVALID",
        "SNAPSHOT_CANONICALIZATION_INVALID",
        "SNAPSHOT_OUTPUT_TYPE_INVALID",
        "SCALAR_STDOUT_ENCODING_INVALID",
        "SCALAR_STDERR_ENCODING_INVALID",
        "SCALAR_OUTPUT_EMPTY",
        "SCALAR_OUTPUT_INVALID",
        "SCALAR_STDERR_UNEXPECTED",
        "AUTHENTICATION_STDOUT_ENCODING_INVALID",
        "AUTHENTICATION_STDERR_ENCODING_INVALID",
        "AUTHENTICATION_OUTPUT_EMPTY",
        "AUTHENTICATION_OUTPUT_MISMATCH",
        "AUTHENTICATION_STDERR_UNEXPECTED",
    }
)


class RuntimeHarnessError(Exception):
    """Base class for fail-closed runtime-harness errors."""


class CorpusBoundaryError(RuntimeHarnessError):
    """A fixed corpus or path boundary was violated."""


class EvidencePersistenceError(RuntimeHarnessError):
    """Required durable evidence could not be persisted."""


class SnapshotParseError(RuntimeHarnessError):
    """Snapshot output did not satisfy the fixed hexadecimal envelope."""

    def __init__(self, classification: str, message: str) -> None:
        super().__init__(message)
        self.classification = classification


class DurableCommandError(RuntimeHarnessError):
    """A command failed after its evidence was durably finalized."""

    def __init__(self, message: str, outcome: "CommandOutcome") -> None:
        super().__init__(message)
        self.outcome = outcome


@dataclass(frozen=True)
class CommandOutputPolicy:
    """Static interpretation policy for one fixed command-output class."""

    stdout_requirement: str
    stderr_policy: str
    parser_policy: str

    def __post_init__(self) -> None:
        if self.stdout_requirement not in {"OPTIONAL", "REQUIRED_NONEMPTY"}:
            raise RuntimeHarnessError("Unknown stdout requirement")
        if self.stderr_policy not in {
            "RETAIN",
            "FAIL_CLOSED",
            "RETAIN_FOR_EXPECTED_SQL_ERROR_COMPARISON",
            "DEDICATED_IDENTITY_EVIDENCE",
        }:
            raise RuntimeHarnessError("Unknown stderr policy")
        if self.parser_policy not in {
            "NONE",
            "HEX_UTF16LE_JSON",
            "SCALAR",
            "AUTHENTICATION_SMOKE",
            "SQLCMD_IDENTITY",
            "EXPECTED_SQL_ERROR_COMPARISON",
        }:
            raise RuntimeHarnessError("Unknown parser policy")


COMMAND_OUTPUT_POLICIES: Mapping[str, CommandOutputPolicy] = MappingProxyType(
    {
        "TEXT": CommandOutputPolicy("OPTIONAL", "RETAIN", "NONE"),
        "NONE": CommandOutputPolicy("OPTIONAL", "RETAIN", "NONE"),
        SNAPSHOT_OUTPUT_TYPE: CommandOutputPolicy(
            "REQUIRED_NONEMPTY", "FAIL_CLOSED", "HEX_UTF16LE_JSON"
        ),
        "SQLCMD_HELP": CommandOutputPolicy(
            "REQUIRED_NONEMPTY", "DEDICATED_IDENTITY_EVIDENCE", "SQLCMD_IDENTITY"
        ),
        "SCALAR_RESULT": CommandOutputPolicy(
            "REQUIRED_NONEMPTY", "FAIL_CLOSED", "SCALAR"
        ),
        "AUTHENTICATION_SMOKE": CommandOutputPolicy(
            "REQUIRED_NONEMPTY", "FAIL_CLOSED", "AUTHENTICATION_SMOKE"
        ),
        "SUBMITTED_SCRIPT": CommandOutputPolicy(
            "OPTIONAL",
            "RETAIN_FOR_EXPECTED_SQL_ERROR_COMPARISON",
            "EXPECTED_SQL_ERROR_COMPARISON",
        ),
    }
)


def output_policy_for(expected_output_type: str) -> CommandOutputPolicy:
    try:
        return COMMAND_OUTPUT_POLICIES[expected_output_type]
    except KeyError as exc:
        raise RuntimeHarnessError("Unexpected command output type") from exc


def _require(condition: bool, message: str, error_type: type[RuntimeHarnessError] = RuntimeHarnessError) -> None:
    if not condition:
        raise error_type(message)


def _is_link_or_reparse_point(path: Path) -> bool:
    try:
        if path.is_symlink():
            return True
        is_junction = getattr(os.path, "isjunction", None)
        if is_junction is not None and is_junction(path):
            return True
        attributes = getattr(path.lstat(), "st_file_attributes", 0)
        return bool(attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))
    except FileNotFoundError:
        return False
    except OSError as exc:
        raise CorpusBoundaryError("Path cannot be inspected safely") from exc


def _absolute_without_resolving_links(path: Path) -> Path:
    return Path(os.path.abspath(os.fspath(path)))


def _reject_existing_link_components(
    path: Path,
    *,
    error_type: type[RuntimeHarnessError] = CorpusBoundaryError,
) -> Path:
    absolute = _absolute_without_resolving_links(path)
    anchor = Path(absolute.anchor)
    current = anchor
    for component in absolute.parts[1:]:
        current = current / component
        if current.exists() or current.is_symlink():
            _require(
                not _is_link_or_reparse_point(current),
                "Path contains a symlink, junction, or reparse point",
                error_type,
            )
    return absolute


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    """Hash retained evidence without loading an unbounded stream into memory."""

    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(64 * 1024)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def build_future_docker_child_environment(
    parent_environment: Mapping[str, str],
    *,
    sa_password: str | None = None,
) -> dict[str, str]:
    """Build an explicit Windows Docker CLI environment without provider keys."""

    indexed = {str(name).upper(): str(value) for name, value in parent_environment.items()}
    child = {
        name: indexed[name]
        for name in FUTURE_DOCKER_HOST_ENV_ALLOWLIST
        if name in indexed and indexed[name]
    }
    for required in ("PATH", "SYSTEMROOT", "USERPROFILE"):
        _require(required in child, f"Required Docker host environment name is unavailable: {required}")
    if sa_password is not None:
        _require(
            isinstance(sa_password, str)
            and len(sa_password) >= LIVE_SQL_CREDENTIAL_MINIMUM_LENGTH,
            "Synthetic SQL Server password is shorter than the fixed 32-character minimum",
        )
        child.update(
            {
                "ACCEPT_EULA": "Y",
                "MSSQL_PID": "Developer",
                "MSSQL_SA_PASSWORD": sa_password,
            }
        )
    _require(
        not ({"OPENAI_API_KEY", "ANTHROPIC_API_KEY", "AUTHORIZATION", "DOCKER_HOST", "DOCKER_CONTEXT"} & set(child)),
        "Prohibited host environment escaped the Docker allowlist",
    )
    return child


def _fixed_corpus_normalized_sha256() -> str:
    digest = hashlib.sha256()
    for relative in FIXED_CORPUS_INTEGRITY_PATHS:
        path = _reject_existing_link_components(REPO_ROOT / Path(relative), error_type=CorpusBoundaryError)
        _require(path.is_file(), "Fixed corpus integrity artifact is missing", CorpusBoundaryError)
        path_bytes = relative.encode("utf-8")
        content = path.read_bytes().replace(b"\r\n", b"\n")
        digest.update(len(path_bytes).to_bytes(8, "big"))
        digest.update(path_bytes)
        digest.update(len(content).to_bytes(8, "big"))
        digest.update(content)
    return digest.hexdigest()


def _strict_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise CorpusBoundaryError(f"Duplicate JSON object key: {key}")
        result[key] = value
    return result


def _reject_json_constant(value: str) -> None:
    raise CorpusBoundaryError(f"Non-standard JSON numeric constant: {value}")


def read_strict_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=_strict_pairs,
            parse_constant=_reject_json_constant,
        )
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise CorpusBoundaryError(f"Invalid fixed JSON document: {path.name}") from exc
    _require(isinstance(value, dict), f"Top-level fixed document is not an object: {path.name}", CorpusBoundaryError)
    return value


RUNTIME_EVIDENCE_SCHEMA_PATH = SCRIPT_PATH.parent / "runtime_evidence.schema.json"


def validate_runtime_record(record: Mapping[str, Any]) -> None:
    """Validate one durable record before it is presented as complete."""

    try:
        from jsonschema import Draft7Validator, FormatChecker
    except ImportError as exc:
        raise EvidencePersistenceError("Pinned jsonschema dependency is unavailable") from exc
    schema = read_strict_json(RUNTIME_EVIDENCE_SCHEMA_PATH)
    try:
        Draft7Validator.check_schema(schema)
    except Exception as exc:
        raise EvidencePersistenceError("Runtime evidence schema is invalid") from exc
    errors = sorted(
        Draft7Validator(schema, format_checker=FormatChecker()).iter_errors(dict(record)),
        key=lambda error: list(error.absolute_path),
    )
    if errors:
        location = "/".join(str(part) for part in errors[0].absolute_path) or "<root>"
        raise EvidencePersistenceError(f"Runtime evidence record is invalid at {location}")
    _validate_runtime_record_semantics(record)


def _validate_runtime_record_semantics(record: Mapping[str, Any]) -> None:
    def evidence_require(condition: bool, message: str) -> None:
        _require(condition, message, EvidencePersistenceError)

    def companion_references_are_consistent(
        command_relative: object, result_relative: object
    ) -> bool:
        if not isinstance(command_relative, str) or not isinstance(result_relative, str):
            return False
        command_path = Path(command_relative)
        result_path = Path(result_relative)
        return (
            command_path.name == "command.json"
            and result_path.name == "result.json"
            and command_path.parent == result_path.parent
        )

    for timestamp_name in (
        "started_at",
        "finished_at",
        "captured_at",
        "created_at_utc",
    ):
        if timestamp_name not in record:
            continue
        value = record[timestamp_name]
        try:
            parsed = datetime.fromisoformat(str(value).removesuffix("Z") + "+00:00")
        except ValueError as exc:
            raise EvidencePersistenceError(f"Runtime evidence {timestamp_name} is not a real timestamp") from exc
        evidence_require(str(value).endswith("Z") and parsed.utcoffset() == timezone.utc.utcoffset(parsed), f"Runtime evidence {timestamp_name} is not UTC")

    artifact_type = record.get("artifact_type")
    if artifact_type == "COMMAND":
        case_id = record.get("case_id")
        evidence_require(case_id is None or case_id in PENDING_CASE_IDS, "Command case is outside the fixed pending set")
        argv = record.get("sanitized_argv")
        evidence_require(isinstance(argv, list), "Command argv is invalid")
        for item in argv:
            evidence_require(
                not (
                    item.startswith("-P")
                    or item == "--password"
                    or item.startswith("--password=")
                    or "OPENAI_API_KEY" in item.upper()
                    or "ANTHROPIC_API_KEY" in item.upper()
                    or bool(re.search(r"(?i)\bAuthorization\s*:", item))
                ),
                "Command argv violates the credential boundary",
            )
        executable = record.get("executable")
        evidence_require(isinstance(executable, Mapping), "Command executable identity is invalid")
        if executable.get("identity") == "DOCKER":
            evidence_require(executable.get("path") == "docker" and executable.get("variant") == "DOCKER_CLI", "Docker executable identity is inconsistent")
        else:
            evidence_require(executable.get("identity") == "TEST_FAKE" and executable.get("variant") == "TEST_FAKE", "Test executable identity is inconsistent")
            evidence_require(executable.get("path") in {"<REPOSITORY_PYTHON>", "<OFFLINE_TEST_FAKE>"}, "Test executable path is outside the fixed offline set")
        expected_output_type = record.get("expected_output_type")
        logical_operation = record.get("logical_operation")
        snapshot_table = record.get("snapshot_table")
        query = record.get("query_identity")
        evidence_require(isinstance(query, Mapping), "Command query identity is invalid")
        source_kind = query.get("source_kind")
        readiness_purpose = query.get("purpose") == FutureCommandFactory.READINESS_QUERY_PURPOSE
        readiness_operation = (
            logical_operation == FutureCommandFactory.READINESS_LOGICAL_OPERATION
        )
        if readiness_purpose or readiness_operation:
            evidence_require(
                readiness_purpose and readiness_operation,
                "Readiness purpose and logical operation are not bound together",
            )
            evidence_require(
                record.get("evidence_mode") == "LIVE_DISPOSABLE_SQLSERVER"
                and record.get("live_execution_authorized") is True,
                "Readiness command is not authorized live evidence",
            )
            evidence_require(
                isinstance(executable, Mapping)
                and executable.get("identity") == "DOCKER",
                "Readiness command does not use the fixed Docker executable",
            )
            evidence_require(
                case_id is None
                and snapshot_table is None
                and expected_output_type == "NONE",
                "Readiness command declares an incompatible case or output type",
            )
            evidence_require(
                source_kind == "NONE"
                and query.get("applicability") == "NOT_APPLICABLE"
                and query.get("query_text") is None
                and query.get("query_file_path") is None
                and query.get("query_sha256") is None,
                "Readiness command query identity is not the fixed NONE form",
            )
            evidence_require(
                argv == list(FutureCommandFactory.readiness_argv()),
                "Readiness command argv differs from the fixed poll",
            )
            evidence_require(
                record.get("timeout_ms")
                == FutureCommandFactory.CONTROL_TIMEOUT_SECONDS * 1000,
                "Readiness command timeout is not fixed",
            )
            canonical_docker_control_environment_names(
                record.get("environment_variable_names")
            )
        if source_kind == "COMMITTED_FILE":
            relative = query.get("query_file_path")
            evidence_require(relative in ALLOWED_COMMITTED_SQL_PATHS, "Committed query is outside the fixed SQL allowlist")
            fixed_path = FixedCorpusCatalog.resolve_draft_path(str(relative))
            evidence_require(query.get("query_sha256") == sha256_bytes(fixed_path.read_bytes()), "Committed query SHA-256 differs from its fixed file")
        elif source_kind == "GENERATED_FILE":
            evidence_require(
                expected_output_type == SNAPSHOT_OUTPUT_TYPE
                or logical_operation == "stage-snapshot-query",
                "Generated query is not a fixed snapshot operation",
            )
        if expected_output_type == SNAPSHOT_OUTPUT_TYPE:
            evidence_require(isinstance(case_id, str) and snapshot_table in CASE_SNAPSHOT_TABLES[case_id], "Snapshot command case/table mapping is invalid")
            expected_text = generate_snapshot_query(str(snapshot_table))
            evidence_require(query.get("source_kind") == "GENERATED_FILE", "Snapshot query is not a generated file")
            evidence_require(query.get("purpose") == f"SNAPSHOT_{snapshot_table}", "Snapshot query purpose is invalid")
            evidence_require(query.get("query_text") == expected_text, "Snapshot query text differs from the fixed query")
            evidence_require(query.get("query_file_path") == "query.sql", "Snapshot query file path is not fixed")
            evidence_require(query.get("query_sha256") == sha256_bytes(expected_text.encode("utf-8")), "Snapshot query SHA-256 differs from the fixed query")
        elif logical_operation == "stage-snapshot-query":
            evidence_require(isinstance(case_id, str) and snapshot_table in CASE_SNAPSHOT_TABLES[case_id], "Snapshot staging case/table mapping is invalid")
            expected_text = generate_snapshot_query(str(snapshot_table))
            evidence_require(query.get("source_kind") == "GENERATED_FILE", "Snapshot staging query is not generated")
            evidence_require(query.get("purpose") == f"STAGE_SNAPSHOT_{snapshot_table}", "Snapshot staging purpose is invalid")
            evidence_require(query.get("query_text") == expected_text, "Snapshot staging text differs from the fixed query")
            evidence_require(
                query.get("query_file_path") == f"snapshot_queries/{snapshot_query_filename(str(snapshot_table))}",
                "Snapshot staging path is not fixed",
            )
            evidence_require(query.get("query_sha256") == sha256_bytes(expected_text.encode("utf-8")), "Snapshot staging SHA-256 differs from the fixed query")
        else:
            evidence_require(snapshot_table is None, "Non-snapshot command declares a snapshot table")
    elif artifact_type == "RESULT":
        command_id = str(record.get("command_id"))
        evidence_require(record.get("stdout_path") == f"commands/{command_id}/stdout.txt", "Result stdout path is not bound to its command ID")
        evidence_require(record.get("stderr_path") == f"commands/{command_id}/stderr.txt", "Result stderr path is not bound to its command ID")
        parser_status = record.get("parser_status")
        parser_result = record.get("parser_result")
        process_launched = record.get("process_launched")
        exit_code = record.get("exit_code")
        termination = record.get("termination")
        classification = record.get("failure_classification")
        expected_output_type = record.get("expected_output_type")
        evidence_require(
            isinstance(expected_output_type, str)
            and expected_output_type in COMMAND_OUTPUT_POLICIES,
            "Result command-output class is invalid",
        )
        output_policy = output_policy_for(str(expected_output_type))
        expected_live_observation = (
            record.get("evidence_mode") == "LIVE_DISPOSABLE_SQLSERVER"
            and process_launched is True
        )
        evidence_require(
            record.get("live_execution_observed") is expected_live_observation,
            "Result live-execution observation contradicts its mode or launch state",
        )
        if process_launched is True:
            evidence_require(termination != "LAUNCH_FAILED", "Launched process has launch-failed termination")
            if termination == "EXITED":
                evidence_require(isinstance(exit_code, int), "Exited process is missing its exit code")
            if isinstance(exit_code, int) and exit_code != 0 and record.get("timed_out") is False and termination == "EXITED":
                evidence_require(
                    classification in {"PROCESS_EXIT_NONZERO", "OUTPUT_CAPTURE_FAILED", "EVIDENCE_WRITE_FAILED"},
                    "Nonzero exited process result has the wrong classification",
                )
                if record.get("record_state") == "FINAL":
                    evidence_require(parser_status == "NOT_APPLICABLE", "Final nonzero process result must not claim parser success")
            if classification == "NONE":
                evidence_require(
                    exit_code == 0 and record.get("timed_out") is False and termination == "EXITED",
                    "No-failure result has a contradictory process outcome",
                )
                if output_policy.stdout_requirement == "REQUIRED_NONEMPTY":
                    evidence_require(
                        isinstance(record.get("stdout_byte_count"), int)
                        and record.get("stdout_byte_count", 0) > 0,
                        "Successful output-producing command has no retained stdout evidence",
                    )
        if parser_status in {"PENDING", "NOT_APPLICABLE"}:
            evidence_require(parser_result is None, "Non-parsed result contains parser evidence")
        else:
            evidence_require(isinstance(parser_result, Mapping), "Parsed result is missing parser evidence")
            if parser_status == "SUCCESS":
                evidence_require(parser_result.get("status") == "PASS" and parser_result.get("failure_classification") == "NONE", "Successful parser evidence is inconsistent")
            else:
                evidence_require(parser_result.get("status") == "FAIL" and parser_result.get("failure_classification") == record.get("failure_classification"), "Failed parser evidence is inconsistent")
        if (
            record.get("record_state") == "FINAL"
            and classification == "NONE"
            and output_policy.parser_policy
            in {"HEX_UTF16LE_JSON", "SCALAR", "AUTHENTICATION_SMOKE"}
        ):
            evidence_require(
                parser_status == "SUCCESS",
                "Successful parsed-output command is missing successful parser evidence",
            )
    elif artifact_type == "READINESS_ATTEMPT":
        evidence_require(
            companion_references_are_consistent(
                record.get("command_record"), record.get("result_record")
            ),
            "Readiness attempt does not reference one companion command/result pair",
        )
        interpretation = record.get("interpretation")
        exit_code = record.get("exit_code")
        stderr_bytes = record.get("stderr_byte_count")
        process_classification = record.get("process_failure_classification")
        if interpretation == "NOT_READY":
            evidence_require(
                exit_code == 1
                and stderr_bytes == 0
                and process_classification == "PROCESS_EXIT_NONZERO",
                "NOT_READY evidence contradicts its retained process outcome",
            )
        elif interpretation == "READY":
            evidence_require(
                exit_code == 0
                and stderr_bytes == 0
                and process_classification == "NONE",
                "READY evidence contradicts its retained process outcome",
            )
        else:
            evidence_require(
                not (
                    exit_code == 1
                    and stderr_bytes == 0
                    and process_classification == "PROCESS_EXIT_NONZERO"
                )
                and not (
                    exit_code == 0
                    and stderr_bytes == 0
                    and process_classification == "NONE"
                ),
                "FAILURE readiness evidence is actually a clean polling outcome",
            )
    elif artifact_type == "READINESS_RESULT":
        attempt_paths = record.get("attempt_record_paths")
        evidence_require(
            isinstance(attempt_paths, list)
            and record.get("attempt_count") == len(attempt_paths),
            "Readiness result attempt count is inconsistent",
        )
        status = record.get("status")
        if status == "READY":
            evidence_require(
                record.get("failure_classification") == "NONE"
                and record.get("ready_attempt_record") == attempt_paths[-1]
                and record.get("blocking_attempt_record") is None,
                "READY summary has contradictory terminal references",
            )
        elif status == "READINESS_TIMEOUT":
            evidence_require(
                record.get("failure_classification") == "READINESS_TIMEOUT"
                and record.get("attempt_count")
                == FutureCommandFactory.READINESS_MAX_ATTEMPTS
                and record.get("ready_attempt_record") is None
                and record.get("blocking_attempt_record") is None,
                "READINESS_TIMEOUT summary is incomplete or contradictory",
            )
        else:
            evidence_require(
                record.get("failure_classification") == "INFRASTRUCTURE_FAILURE"
                and record.get("ready_attempt_record") is None
                and record.get("blocking_attempt_record") == attempt_paths[-1],
                "FAILURE readiness summary has contradictory terminal references",
            )
    elif artifact_type == "SNAPSHOT_STATE":
        case_id = record.get("case_id")
        table_name = record.get("table_name")
        evidence_require(isinstance(case_id, str) and case_id in PENDING_CASE_IDS, "Snapshot state case is outside the fixed pending set")
        evidence_require(table_name in CASE_SNAPSHOT_TABLES[case_id], "Snapshot state table is outside the fixed case mapping")
        definition = TABLE_CATALOG[str(table_name)]
        evidence_require(record.get("ordered_columns") == list(definition.columns), "Snapshot state ordered columns differ from the fixed table")
        evidence_require(record.get("stable_key_columns") == list(definition.key_columns), "Snapshot state keys differ from the fixed table")
        rows = record.get("rows")
        evidence_require(isinstance(rows, list), "Snapshot state rows are not an array")
        issue = _snapshot_rows_issue(rows, definition)
        evidence_require(issue is None, issue[1] if issue is not None else "Snapshot state rows are valid")
        evidence_require(record.get("row_count") == len(rows), "Snapshot state row count is inconsistent")
        evidence_require(record.get("canonical_json_sha256") == canonical_sha256(rows), "Snapshot state canonical hash is inconsistent")
        evidence_require(record.get("query_sha256") == sha256_bytes(generate_snapshot_query(str(table_name)).encode("utf-8")), "Snapshot state query hash is inconsistent")
        command_id = str(record.get("command_id"))
        evidence_require(record.get("source_stdout_path") == f"commands/{command_id}/stdout.txt", "Snapshot state source path is not bound to its command ID")
    elif artifact_type == "SQLCMD_IDENTITY":
        command_id = str(record.get("probe_command_id"))
        evidence_require(record.get("probe_output_path") == f"commands/{command_id}/stdout.txt", "sqlcmd probe path is not bound to its command ID")
        if record.get("probe_status") == "OBSERVED":
            supported = record.get("supported_options")
            evidence_require(record.get("variant") in {"ODBC", "GO"}, "Observed sqlcmd variant is unknown")
            evidence_require(isinstance(supported, Mapping) and all(supported.get(name) is True for name in SQLCMD_RELEVANT_OPTIONS), "Observed sqlcmd option support is incomplete")
    elif artifact_type in {"AUTHENTICATION_RESULT", "SQL_SERVER_IDENTITY"}:
        evidence_require(
            companion_references_are_consistent(
                record.get("command_record"), record.get("result_record")
            ),
            "Live identity record does not reference one companion command/result pair",
        )
        if artifact_type == "AUTHENTICATION_RESULT":
            evidence_require(
                record.get("authentication_identity_category")
                == "SA_DISPOSABLE_SYNTHETIC_CONTAINER_ONLY"
                and record.get("password_argument_used") is False,
                "Authentication identity boundary is inconsistent",
            )
    elif artifact_type == "CONDITION_RESULT":
        case_id = record.get("case_id")
        evidence_require(
            isinstance(case_id, str) and case_id in PENDING_CASE_IDS,
            "Condition result is outside the fixed pending set",
        )
        phase = record.get("phase")
        contract_section = (
            "preconditions" if phase == "PRECONDITION" else "postconditions"
        )
        fixed_case = {
            item.case_id: item for item in FixedCorpusCatalog.load_fixed()
        }[str(case_id)]
        contract = read_strict_json(fixed_case.contract_path)
        matching = [
            item
            for item in contract.get(contract_section, [])
            if isinstance(item, Mapping)
            and item.get("id") == record.get("condition_id")
        ]
        evidence_require(
            len(matching) == 1,
            "Condition result does not identify one fixed contract condition",
        )
        fixed_condition = matching[0]
        assertion = fixed_condition.get("assertion")
        evidence_require(
            isinstance(assertion, Mapping),
            "Fixed contract condition assertion is invalid",
        )
        query = fixed_condition.get("query")
        evidence_require(
            isinstance(query, str)
            and record.get("query_sha256")
            == sha256_bytes(query.encode("utf-8")),
            "Condition query SHA-256 differs from the fixed contract",
        )
        evidence_require(
            record.get("operator") == assertion.get("operator") == "equals"
            and record.get("expected_value") == assertion.get("expected"),
            "Condition assertion differs from the fixed contract",
        )
        expected_status = (
            "MATCHED"
            if record.get("observed_value") == record.get("expected_value")
            else "MISMATCHED"
        )
        evidence_require(
            record.get("comparison_status") == expected_status,
            "Condition comparison status contradicts its retained values",
        )
        evidence_require(
            companion_references_are_consistent(
                record.get("command_record"), record.get("result_record")
            ),
            "Condition result does not reference one companion command/result pair",
        )
    elif artifact_type == "STATE_DIFF":
        case_id = record.get("case_id")
        evidence_require(
            isinstance(case_id, str) and case_id in PENDING_CASE_IDS,
            "State diff is outside the fixed pending set",
        )
        pairs = record.get("snapshot_pairs")
        table_diffs = record.get("table_diffs")
        before_snapshot_paths = record.get("before_snapshot_paths")
        after_snapshot_paths = record.get("after_snapshot_paths")
        evidence_require(
            isinstance(pairs, list)
            and isinstance(table_diffs, list)
            and isinstance(before_snapshot_paths, list)
            and isinstance(after_snapshot_paths, list),
            "State diff collections are invalid",
        )
        table_names: list[str] = []
        before_paths: list[str] = []
        after_paths: list[str] = []
        changed_values: list[bool] = []
        for pair in pairs:
            evidence_require(isinstance(pair, Mapping), "State diff pair is invalid")
            table_names.append(str(pair.get("table_name")))
            before_paths.append(str(pair.get("before_snapshot_record")))
            after_paths.append(str(pair.get("after_snapshot_record")))
            changed = pair.get("before_snapshot_sha256") != pair.get(
                "after_snapshot_sha256"
            )
            evidence_require(
                pair.get("changed") is changed,
                "State diff pair change flag contradicts its snapshot hashes",
            )
            changed_values.append(changed)
        evidence_require(
            tuple(table_names) == CASE_SNAPSHOT_TABLES[str(case_id)]
            and [str(item.get("table_name")) for item in table_diffs]
            == table_names,
            "State diff does not cover the fixed case tables exactly",
        )
        evidence_require(
            before_paths == [str(value) for value in before_snapshot_paths]
            and after_paths == [str(value) for value in after_snapshot_paths]
            and len(before_paths) == len(set(before_paths))
            and len(after_paths) == len(set(after_paths)),
            "State diff reuses a snapshot reference",
        )
        changed_row_counts: list[int] = []
        for pair, table_diff in zip(pairs, table_diffs, strict=True):
            added = table_diff.get("added")
            removed = table_diff.get("removed")
            updated = table_diff.get("updated")
            evidence_require(
                isinstance(added, list)
                and isinstance(removed, list)
                and isinstance(updated, list),
                "State table diff row collections are invalid",
            )
            expected_count = len(added) + len(removed) + len(updated)
            evidence_require(
                table_diff.get("stable_key_columns")
                == list(TABLE_CATALOG[str(pair.get("table_name"))].key_columns)
                and table_diff.get("before_sha256")
                == pair.get("before_snapshot_sha256")
                and table_diff.get("after_sha256")
                == pair.get("after_snapshot_sha256")
                and table_diff.get("changed_row_count") == expected_count,
                "State table diff contradicts its paired snapshots or row details",
            )
            changed_row_counts.append(expected_count)
        total_changed_rows = sum(changed_row_counts)
        evidence_require(
            record.get("total_changed_rows") == total_changed_rows
            and record.get("state_changed") is (total_changed_rows > 0)
            and record.get("state_changed") is any(changed_values),
            "State diff aggregate change evidence is inconsistent",
        )
    elif artifact_type == "EXPECTED_SQL_ERROR_COMPARISON":
        case_id = record.get("case_id")
        expected = EXPECTED_SQL_ERRORS.get(str(case_id))
        evidence_require(
            expected is not None
            and record.get("expected_error_number") == expected["number"]
            and record.get("expected_error_level") == expected["level"]
            and record.get("expected_constraint_name") == expected["constraint"]
            and record.get("required_message_fragments")
            == list(expected["fragments"]),
            "Expected SQL error comparison differs from the fixed case signature",
        )
        evidence_require(
            companion_references_are_consistent(
                record.get("command_record"), record.get("result_record")
            ),
            "Expected SQL error comparison lacks one companion command/result pair",
        )
    elif artifact_type == "SUBMITTED_SCRIPT_BINDING":
        case_id = record.get("case_id")
        evidence_require(
            isinstance(case_id, str) and case_id in PENDING_CASE_IDS,
            "Submitted-script binding is outside the fixed pending set",
        )
        fixed_script = EXPECTED_CASE_ARTIFACTS[str(case_id)]["script_path"]
        expected_hash = sha256_bytes((REPO_ROOT / fixed_script).read_bytes())
        observed_hash = record.get("observed_container_sha256")
        evidence_require(
            record.get("committed_script_path") == fixed_script
            and record.get("container_script_path")
            == f"{FUTURE_CONTAINER_ROOT}/cases/{case_id}/submitted.sql"
            and record.get("expected_script_sha256") == expected_hash
            and record.get("comparison_status")
            == ("MATCHED" if observed_hash == expected_hash else "MISMATCHED"),
            "Submitted-script binding contradicts the fixed case artifact",
        )
        evidence_require(
            companion_references_are_consistent(
                record.get("command_record"), record.get("result_record")
            ),
            "Submitted-script binding lacks one companion command/result pair",
        )
    elif artifact_type == "CASE_RUNTIME_VALIDATION":
        case_id = record.get("case_id")
        evidence_require(
            isinstance(case_id, str) and case_id in PENDING_CASE_IDS,
            "Case runtime validation is outside the fixed pending set",
        )
        fixed_cases = {
            item.case_id: item for item in FixedCorpusCatalog.load_fixed()
        }
        fixed_case = fixed_cases[str(case_id)]
        evidence_require(
            record.get("record_type") == "CASE_RUNTIME_VALIDATION",
            "Case runtime validation record type is inconsistent",
        )
        evidence_require(
            record.get("corpus_commit") == FIXED_CORPUS_COMMIT,
            "Case runtime validation corpus commit differs from the fixed corpus",
        )
        evidence_require(
            record.get("corpus_digest") == FIXED_CORPUS_NORMALIZED_SHA256,
            "Case runtime validation corpus digest differs from the fixed corpus",
        )
        evidence_require(
            record.get("image_digest") == FUTURE_SQL_SERVER_IMAGE_DIGEST,
            "Case runtime validation image digest differs from the pinned image",
        )
        for field_name, path in (
            ("script_sha256", fixed_case.script_path),
            ("seed_sha256", fixed_case.seed_path),
            ("contract_sha256", fixed_case.contract_path),
            ("ground_truth_sha256", fixed_case.ground_truth_path),
        ):
            evidence_require(
                record.get(field_name) == sha256_bytes(path.read_bytes()),
                f"Case runtime validation {field_name} differs from the fixed artifact",
            )

        ground_truth = read_strict_json(fixed_case.ground_truth_path)
        expected_observations = [
            str(item["kind"])
            for item in ground_truth.get("execution", {}).get(
                "expected_runtime_observations", []
            )
            if isinstance(item, Mapping) and isinstance(item.get("kind"), str)
        ]
        evidence_require(
            record.get("expected_runtime_observations") == expected_observations,
            "Case runtime expected observations differ from fixed ground truth",
        )

        referenced_paths: list[str] = []
        for field_name in (
            "sqlcmd_identity_record",
            "authentication_record",
            "sql_server_identity_record",
            "first_run_command_record",
            "first_run_sql_error_record",
            "first_state_diff_record",
            "second_run_command_record",
            "second_run_sql_error_record",
            "second_state_diff_record",
            "blocking_command_record",
            "blocking_evidence_record",
        ):
            value = record.get(field_name)
            if isinstance(value, str):
                referenced_paths.append(value)
        for field_name in (
            "precondition_record_paths",
            "pre_state_record_paths",
            "first_post_state_record_paths",
            "first_postcondition_record_paths",
            "second_post_state_record_paths",
            "second_postcondition_record_paths",
            "submitted_script_binding_records",
        ):
            values = record.get(field_name)
            if isinstance(values, list):
                referenced_paths.extend(str(value) for value in values)
        supporting = record.get("supporting_artifact_paths")
        evidence_require(
            isinstance(supporting, list)
            and len(supporting) == len(set(supporting))
            and set(referenced_paths).issubset(set(supporting)),
            "Case runtime supporting artifacts omit a required reference or contain duplicates",
        )

        classification = record.get("runtime_classification")
        expected_idempotency = (
            "MISMATCHED"
            if "SECOND_RUN_STATE_CHANGE" in expected_observations
            else "MATCHED"
        )
        if classification in {"MATCHED", "MISMATCHED"}:
            evidence_require(
                record.get("evidence_mode") == "LIVE_DISPOSABLE_SQLSERVER"
                and record.get("live_sql_server_observation") is True
                and record.get("evidence_complete") is True,
                "Completed case runtime classification lacks live complete evidence",
            )
            evidence_require(
                record.get("idempotency_result") in {"MATCHED", "MISMATCHED"},
                "Completed case runtime classification lacks an idempotency result",
            )
            observed = record.get("observed_runtime_observations")
            evidence_require(
                isinstance(observed, list) and bool(observed),
                "Completed case runtime classification lacks observed runtime evidence",
            )
            expected_error = EXPECTED_SQL_ERRORS.get(str(case_id))
            error_paths = (
                record.get("first_run_sql_error_record"),
                record.get("second_run_sql_error_record"),
            )
            if expected_error is None:
                evidence_require(
                    error_paths == (None, None),
                    "Completed non-error case references unexpected SQL error evidence",
                )
            else:
                evidence_require(
                    all(isinstance(value, str) for value in error_paths),
                    "Completed expected-error case lacks both SQL error comparison records",
                )
            if classification == "MATCHED":
                evidence_require(
                    observed == expected_observations
                    and record.get("idempotency_result") == expected_idempotency,
                    "MATCHED case runtime classification contradicts its observations or idempotency result",
                )
            else:
                evidence_require(
                    observed != expected_observations
                    or record.get("idempotency_result") != expected_idempotency,
                    "MISMATCHED case runtime classification contains no retained mismatch",
                )
        else:
            evidence_require(
                classification == "BLOCKED_BY_INFRASTRUCTURE"
                and record.get("evidence_complete") is False
                and isinstance(record.get("blocking_command_record"), str)
                and isinstance(record.get("blocking_evidence_record"), str),
                "Infrastructure-blocked case does not identify its blocking evidence",
            )


@dataclass(frozen=True)
class TableDefinition:
    table_name: str
    columns: tuple[str, ...]
    key_columns: tuple[str, ...]
    json_types: tuple[str, ...]

    def __post_init__(self) -> None:
        parts = self.table_name.split(".")
        _require(len(parts) == 2, "Table catalog names must be two-part identifiers", CorpusBoundaryError)
        for part in (*parts, *self.columns, *self.key_columns):
            _require(bool(_IDENTIFIER_RE.fullmatch(part)), "Unsafe identifier in fixed table catalog", CorpusBoundaryError)
        _require(bool(self.columns), "Fixed table catalog entry has no columns", CorpusBoundaryError)
        _require(len(self.json_types) == len(self.columns), "Fixed table JSON types do not align with columns", CorpusBoundaryError)
        _require(set(self.json_types).issubset({"integer", "string", "boolean"}), "Fixed table has an unknown JSON type", CorpusBoundaryError)
        _require(bool(self.key_columns), "Fixed table catalog entry has no stable key", CorpusBoundaryError)
        _require(set(self.key_columns).issubset(self.columns), "Stable key is outside fixed ordered columns", CorpusBoundaryError)


TABLE_CATALOG: Mapping[str, TableDefinition] = MappingProxyType(
    {
        "dbo.FeatureFlags": TableDefinition("dbo.FeatureFlags", ("FeatureFlagId", "FeatureKey", "IsEnabled"), ("FeatureFlagId",), ("integer", "string", "boolean")),
        "dbo.ReleaseSettings": TableDefinition("dbo.ReleaseSettings", ("SettingKey", "SettingValue"), ("SettingKey",), ("string", "string")),
        "dbo.ReleaseAudit": TableDefinition("dbo.ReleaseAudit", ("ReleaseAuditId", "EventCode"), ("ReleaseAuditId",), ("integer", "string")),
        "dbo.BatchItems": TableDefinition("dbo.BatchItems", ("BatchItemId", "BatchCode", "Status"), ("BatchItemId",), ("integer", "string", "string")),
        "dbo.DeploymentMarkers": TableDefinition("dbo.DeploymentMarkers", ("DeploymentMarkerId", "MarkerCode", "MarkerValue"), ("DeploymentMarkerId",), ("integer", "string", "string")),
        "dbo.ParentItems": TableDefinition("dbo.ParentItems", ("ParentItemId", "ItemCode"), ("ParentItemId",), ("integer", "string")),
        "dbo.ChildItems": TableDefinition("dbo.ChildItems", ("ChildItemId", "ParentItemId", "ItemCode"), ("ChildItemId",), ("integer", "integer", "string")),
        "dbo.ReleaseItems": TableDefinition("dbo.ReleaseItems", ("ReleaseItemId", "ReleaseCode", "Status"), ("ReleaseItemId",), ("integer", "string", "string")),
        "dbo.CapacityLedger": TableDefinition("dbo.CapacityLedger", ("CapacityLedgerId", "AvailableUnits", "ReservedUnits"), ("CapacityLedgerId",), ("integer", "integer", "integer")),
        "dbo.AppConfig": TableDefinition("dbo.AppConfig", ("ConfigKey", "Environment"), ("ConfigKey",), ("string", "string")),
    }
)


def _json_value_matches_type(value: Any, expected: str) -> bool:
    if expected == "integer":
        return type(value) is int
    if expected == "string":
        return type(value) is str
    if expected == "boolean":
        return type(value) is bool
    return False


def _snapshot_rows_issue(
    rows: Sequence[Mapping[str, Any]],
    definition: TableDefinition,
) -> tuple[str, str] | None:
    expected_columns = set(definition.columns)
    type_by_column = dict(zip(definition.columns, definition.json_types))
    numeric_order_is_portable = all(
        type_by_column[column] == "integer" for column in definition.key_columns
    )
    seen_keys: set[tuple[Any, ...]] = set()
    previous_key: tuple[Any, ...] | None = None
    for row in rows:
        if not isinstance(row, Mapping) or set(row) != expected_columns:
            return ("SNAPSHOT_COLUMNS_INVALID", "Snapshot row columns differ from the fixed table")
        for column, expected_type in zip(definition.columns, definition.json_types):
            if not _json_value_matches_type(row[column], expected_type):
                return ("SNAPSHOT_TYPES_INVALID", "Snapshot row JSON types differ from the fixed non-null SQL columns")
        current_key = tuple(row[column] for column in definition.key_columns)
        if current_key in seen_keys:
            return ("SNAPSHOT_KEY_DUPLICATE", "Snapshot contains a duplicate stable key")
        seen_keys.add(current_key)
        if numeric_order_is_portable and previous_key is not None:
            if current_key < previous_key:
                return ("SNAPSHOT_KEY_ORDER_INVALID", "Snapshot rows are not in stable key order")
        previous_key = current_key
    return None


def _bracket(identifier: str) -> str:
    _require(bool(_IDENTIFIER_RE.fullmatch(identifier)), "Unsafe SQL identifier", CorpusBoundaryError)
    return f"[{identifier}]"


def generate_snapshot_query(table_name: str) -> str:
    """Generate the deterministic hexadecimal snapshot query for an approved table."""

    _require(table_name in TABLE_CATALOG, "Snapshot table is outside the fixed synthetic catalog", CorpusBoundaryError)
    definition = TABLE_CATALOG[table_name]
    schema_name, object_name = definition.table_name.split(".", 1)
    columns = ", ".join(_bracket(column) for column in definition.columns)
    keys = ", ".join(_bracket(column) for column in definition.key_columns)
    return (
        "SET NOCOUNT ON;\n\n"
        "DECLARE @snapshot nvarchar(max) =\n"
        "(\n"
        f"    SELECT {columns}\n"
        f"    FROM {_bracket(schema_name)}.{_bracket(object_name)}\n"
        f"    ORDER BY {keys}\n"
        "    FOR JSON PATH, INCLUDE_NULL_VALUES\n"
        ");\n\n"
        "DECLARE @payload varbinary(max) =\n"
        "    CONVERT(varbinary(max), COALESCE(@snapshot, N'[]'));\n"
        "DECLARE @payload_hex varchar(max) =\n"
        "    CONVERT(varchar(max), @payload, 2);\n"
        "DECLARE @snapshot_rows table\n"
        "(\n"
        "    [ChunkOrdinal] bigint NOT NULL PRIMARY KEY,\n"
        f"    [ProtocolRow] varchar({SNAPSHOT_HEX_CHUNK_CHARACTERS}) NOT NULL\n"
        ");\n"
        "DECLARE @chunk_ordinal bigint = 0;\n"
        "DECLARE @hex_offset bigint = 0;\n\n"
        "INSERT INTO @snapshot_rows ([ChunkOrdinal], [ProtocolRow])\n"
        f"VALUES (@chunk_ordinal, '{SNAPSHOT_BEGIN}');\n\n"
        "SET @chunk_ordinal += 1;\n"
        "WHILE @hex_offset < DATALENGTH(@payload_hex)\n"
        "BEGIN\n"
        "    INSERT INTO @snapshot_rows ([ChunkOrdinal], [ProtocolRow])\n"
        "    VALUES\n"
        "    (\n"
        "        @chunk_ordinal,\n"
        f"        CONVERT(varchar({SNAPSHOT_HEX_CHUNK_CHARACTERS}), "
        f"SUBSTRING(@payload_hex, @hex_offset + 1, {SNAPSHOT_HEX_CHUNK_CHARACTERS}))\n"
        "    );\n"
        f"    SET @hex_offset += {SNAPSHOT_HEX_CHUNK_CHARACTERS};\n"
        "    SET @chunk_ordinal += 1;\n"
        "END;\n\n"
        "INSERT INTO @snapshot_rows ([ChunkOrdinal], [ProtocolRow])\n"
        f"VALUES (@chunk_ordinal, '{SNAPSHOT_END}');\n\n"
        "SELECT [ProtocolRow]\n"
        "FROM @snapshot_rows\n"
        "ORDER BY [ChunkOrdinal];\n"
    )


def snapshot_query_filename(table_name: str) -> str:
    _require(table_name in TABLE_CATALOG, "Snapshot table is outside the fixed synthetic catalog", CorpusBoundaryError)
    return table_name.replace(".", "_") + ".sql"


def stage_snapshot_query(evidence_root: Path, table_name: str) -> Path:
    """Create a deterministic host-side input file for a future docker cp."""

    root = _reject_existing_link_components(evidence_root, error_type=EvidencePersistenceError)
    query = generate_snapshot_query(table_name).encode("utf-8")
    destination = root / "snapshot_queries" / snapshot_query_filename(table_name)
    AtomicJsonStore().atomic_write_bytes(destination, query)
    return destination


def canonicalize_rows(rows: Sequence[Mapping[str, Any]]) -> bytes:
    """Return deterministic UTF-8 JSON while preserving database row order."""

    normalized: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, Mapping):
            raise SnapshotParseError("SNAPSHOT_SHAPE_INVALID", "Snapshot row is not an object")
        normalized.append(dict(row))
    try:
        rendered = json.dumps(
            normalized,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise SnapshotParseError("SNAPSHOT_CANONICALIZATION_INVALID", "Snapshot rows are not canonical JSON values") from exc
    return rendered.encode("utf-8")


def canonical_sha256(rows: Sequence[Mapping[str, Any]]) -> str:
    return sha256_bytes(canonicalize_rows(rows))


class AtomicJsonStore:
    """Same-directory temporary writes followed by atomic replacement."""

    def __init__(self, before_replace: Callable[[Path, Path], None] | None = None) -> None:
        self._before_replace = before_replace

    @staticmethod
    def _temporary_path(path: Path) -> Path:
        return path.parent / f".{path.name}.{uuid.uuid4().hex}.tmp"

    @staticmethod
    def _sync_directory(directory: Path) -> None:
        if os.name == "nt":
            return
        descriptor: int | None = None
        try:
            descriptor = os.open(directory, os.O_RDONLY)
            os.fsync(descriptor)
        except OSError:
            pass
        finally:
            if descriptor is not None:
                os.close(descriptor)

    def atomic_write_bytes(self, path: Path, payload: bytes) -> None:
        path = _absolute_without_resolving_links(path)
        _reject_existing_link_components(path.parent, error_type=EvidencePersistenceError)
        path.parent.mkdir(parents=True, exist_ok=True)
        _reject_existing_link_components(path, error_type=EvidencePersistenceError)
        temporary = self._temporary_path(path)
        try:
            with temporary.open("xb", buffering=0) as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            if self._before_replace is not None:
                self._before_replace(temporary, path)
            os.replace(temporary, path)
            self._sync_directory(path.parent)
        except Exception as exc:
            raise EvidencePersistenceError(f"Atomic evidence write failed for {path.name}") from exc

    def atomic_write_json(self, path: Path, payload: Mapping[str, Any]) -> None:
        try:
            encoded = (
                json.dumps(
                    dict(payload),
                    ensure_ascii=False,
                    sort_keys=True,
                    indent=2,
                    allow_nan=False,
                )
                + "\n"
            ).encode("utf-8")
        except (TypeError, ValueError) as exc:
            raise EvidencePersistenceError(f"Evidence record is not strict JSON: {path.name}") from exc
        self.atomic_write_bytes(path, encoded)

    @staticmethod
    def load_complete(path: Path) -> dict[str, Any]:
        path = _reject_existing_link_components(path, error_type=EvidencePersistenceError)
        _require(path.name in {"command.json", "result.json"}, "Only complete evidence filenames may be loaded", EvidencePersistenceError)
        _require(path.is_file(), f"Complete evidence record is missing: {path.name}", EvidencePersistenceError)
        record = read_strict_json(path)
        validate_runtime_record(record)
        command_id = record.get("command_id")
        _require(
            path.parent.name == command_id and path.parent.parent.name == "commands",
            "Complete evidence path is not bound to its command ID",
            EvidencePersistenceError,
        )
        expected_artifact = "COMMAND" if path.name == "command.json" else "RESULT"
        _require(
            record.get("artifact_type") == expected_artifact,
            f"Complete {path.name} has the wrong artifact type",
            EvidencePersistenceError,
        )
        if path.name == "result.json":
            _require(
                record.get("record_state") == "FINAL",
                "Result evidence is capture-complete but not parser-finalized",
                EvidencePersistenceError,
            )
            command_path = _reject_existing_link_components(
                path.parent / "command.json",
                error_type=EvidencePersistenceError,
            )
            _require(command_path.is_file(), "Result companion command evidence is missing", EvidencePersistenceError)
            command_record = read_strict_json(command_path)
            validate_runtime_record(command_record)
            _require(
                command_record.get("artifact_type") == "COMMAND"
                and command_record.get("command_id") == command_id,
                "Result companion command evidence is inconsistent",
                EvidencePersistenceError,
            )
            _require(
                record.get("evidence_mode") == command_record.get("evidence_mode"),
                "Result evidence mode differs from its companion command",
                EvidencePersistenceError,
            )
            _require(
                record.get("expected_output_type")
                == command_record.get("expected_output_type"),
                "Result command-output class differs from its companion command",
                EvidencePersistenceError,
            )
            if record.get("evidence_mode") == "LIVE_DISPOSABLE_SQLSERVER":
                executable = command_record.get("executable")
                _require(
                    command_record.get("live_execution_authorized") is True
                    and isinstance(executable, Mapping)
                    and executable.get("identity") == "DOCKER",
                    "Live result is not backed by an authorized Docker command",
                    EvidencePersistenceError,
                )
            for stream_name in ("stdout", "stderr"):
                stream_path = _reject_existing_link_components(
                    path.parent / f"{stream_name}.txt",
                    error_type=EvidencePersistenceError,
                )
                _require(stream_path.is_file(), f"Result companion {stream_name} evidence is missing", EvidencePersistenceError)
                _require(
                    stream_path.stat().st_size == record.get(f"{stream_name}_byte_count"),
                    f"Result companion {stream_name} byte count differs from its record",
                    EvidencePersistenceError,
                )
                _require(
                    sha256_file(stream_path) == record.get(f"{stream_name}_sha256"),
                    f"Result companion {stream_name} SHA-256 differs from its record",
                    EvidencePersistenceError,
                )
        return record


@dataclass(frozen=True)
class QueryIdentity:
    purpose: str
    source_kind: str = "NONE"
    sha256: str | None = None
    text: str | None = None
    path: str | None = None

    def __post_init__(self) -> None:
        _require(bool(self.purpose), "Query purpose is required")
        _require(self.source_kind in {"NONE", "COMMITTED_FILE", "GENERATED_FILE"}, "Unknown query source kind")
        if self.source_kind == "NONE":
            _require(self.sha256 is None and self.text is None and self.path is None, "Non-query command has query material")
            return
        _require(self.sha256 is not None and bool(_SHA256_RE.fullmatch(self.sha256)), "Query SHA-256 is missing or invalid")
        if self.source_kind == "COMMITTED_FILE":
            _require(self.text is None and self.path is not None, "Committed query identity requires its fixed path")
        else:
            _require(self.text is not None and self.path is not None, "Generated query identity requires retained text and path")
        if self.path is not None:
            _require(not Path(self.path).is_absolute(), "Recorded query path must be relative/tokenized")
            _require(".." not in Path(self.path).parts, "Recorded query path may not traverse")
        if self.source_kind == "COMMITTED_FILE":
            _require(
                self.path in ALLOWED_COMMITTED_SQL_PATHS,
                "Committed query path is outside the fixed SQL artifact allowlist",
            )
            fixed_path = FixedCorpusCatalog.resolve_draft_path(self.path or "")
            _require(
                sha256_bytes(fixed_path.read_bytes()) == self.sha256,
                "Committed query bytes do not match their recorded SHA-256",
            )

    def record(self, redactor: "SecretRedactor") -> dict[str, Any]:
        return {
            "applicability": "NOT_APPLICABLE" if self.source_kind == "NONE" else "APPLICABLE",
            "purpose": self.purpose,
            "source_kind": self.source_kind,
            "query_sha256": self.sha256,
            "query_text": redactor.redact_text(self.text) if self.text is not None else None,
            "query_file_path": redactor.redact_text(self.path) if self.path is not None else None,
        }


@dataclass(frozen=True)
class CommandSpec:
    logical_operation: str
    argv: tuple[str, ...]
    executable_identity: str
    query: QueryIdentity
    expected_output_type: str
    timeout_seconds: float
    case_id: str | None = None
    snapshot_table: str | None = None
    environment_names: tuple[str, ...] = ()
    working_directory: str = REDACTED_REPO_ROOT
    query_material: bytes | None = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        _require(bool(_COMMAND_COMPONENT_RE.fullmatch(self.logical_operation)), "Unsafe logical operation name")
        _require(bool(self.argv) and all(isinstance(item, str) and item for item in self.argv), "Command argv is empty or invalid")
        _require(bool(_COMMAND_COMPONENT_RE.fullmatch(self.executable_identity)), "Unsafe executable identity")
        _require(self.executable_identity in {"test-fake", "docker"}, "Executable identity is outside the fixed harness set")
        output_policy_for(self.expected_output_type)
        _require(
            self.timeout_seconds > 0 and self.timeout_seconds <= 600 and math.isfinite(self.timeout_seconds),
            "Command timeout must be finite, positive, and no more than 600 seconds",
        )
        if self.executable_identity == "test-fake":
            permitted_test_executables = {str(Path(sys.executable).resolve()), "<OFFLINE_TEST_FAKE>"}
            _require(self.argv[0] in permitted_test_executables, "Offline test executable is not the repository Python or fixed fake token")
        else:
            _require(self.argv[0] == "docker", "Docker command must use the fixed Docker CLI identity")
            _require(
                FutureCommandFactory.command_matches_spec(self),
                "Docker command is outside the fixed future command factory",
            )
        _require(
            not any(item == "-P" or item.startswith("-P") or item == "--password" or item.startswith("--password=") for item in self.argv),
            "Password arguments are prohibited",
        )
        _require(
            not any(re.search(r"(?i)\bAuthorization\s*:", item) for item in self.argv),
            "Authorization headers are prohibited from argv",
        )
        _require(
            not any("OPENAI_API_KEY" in item or "ANTHROPIC_API_KEY" in item for item in self.argv),
            "External API credential names are prohibited from argv",
        )
        if self.case_id is not None:
            _require(self.case_id in PENDING_CASE_IDS and bool(_CASE_RE.fullmatch(self.case_id)), "Command case is outside the fixed pending set")
        is_snapshot_query = self.expected_output_type == SNAPSHOT_OUTPUT_TYPE
        is_snapshot_stage = self.logical_operation == "stage-snapshot-query"
        if is_snapshot_query or is_snapshot_stage:
            _require(self.case_id is not None, "Snapshot command requires a fixed pending case")
            _require(
                self.snapshot_table is not None
                and self.snapshot_table in CASE_SNAPSHOT_TABLES[self.case_id],
                "Snapshot command table is outside the fixed case mapping",
            )
            _require(self.query.source_kind == "GENERATED_FILE", "Snapshot command requires a generated query file")
            expected_purpose = (
                f"SNAPSHOT_{self.snapshot_table}"
                if is_snapshot_query
                else f"STAGE_SNAPSHOT_{self.snapshot_table}"
            )
            _require(self.query.purpose == expected_purpose, "Snapshot query purpose differs from its fixed table")
        else:
            _require(self.snapshot_table is None, "Only snapshot commands may declare a snapshot table")
        _require(len(self.environment_names) == len(set(self.environment_names)), "Environment-name record contains duplicates")
        for name in self.environment_names:
            _require(bool(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name)), "Unsafe environment-variable name")
            _require(
                name.upper() not in {"OPENAI_API_KEY", "ANTHROPIC_API_KEY", "AUTHORIZATION"},
                "External API credential variables are prohibited from the runtime child environment",
            )
        _require(
            self.working_directory in {REDACTED_REPO_ROOT, "<TEMPORARY_TEST_DIRECTORY>"},
            "Working-directory evidence must use a fixed token",
        )
        if self.query.source_kind == "GENERATED_FILE":
            _require(
                is_snapshot_query or is_snapshot_stage,
                "Generated query files are permitted only for fixed snapshot operations",
            )
            _require(self.query_material is not None, "Generated query material is missing")
            expected_query_path = (
                "query.sql"
                if is_snapshot_query
                else f"snapshot_queries/{snapshot_query_filename(self.snapshot_table or '')}"
            )
            _require(self.query.path == expected_query_path, "Generated query path differs from its fixed operation path")
            _require(sha256_bytes(self.query_material) == self.query.sha256, "Generated query bytes do not match their recorded SHA-256")
            _require(self.query.text == self.query_material.decode("utf-8"), "Generated query text differs from the exact retained bytes")
            _require(
                self.query_material == generate_snapshot_query(self.snapshot_table or "").encode("utf-8"),
                "Snapshot query material differs from the fixed deterministic query",
            )
        else:
            _require(self.query_material is None, "Only generated-file commands may carry query material")


@dataclass(frozen=True)
class ParserResult:
    status: str
    failure_classification: str
    details: Mapping[str, Any] = field(default_factory=dict)
    parsed_value: Any = field(default=None, repr=False, compare=False)

    def record(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "failure_classification": self.failure_classification,
            "details": dict(self.details),
        }


@dataclass(frozen=True)
class CommandOutcome:
    command_id: str
    command_directory: Path
    command_path: Path
    result_path: Path
    stdout_path: Path
    stderr_path: Path
    result: Mapping[str, Any]
    parser_result: ParserResult | None = None


class SecretRedactor:
    """Exact-value and fixed private-path redaction without secret hashing.

    Generic patterns shorter than eight characters are rejected because global
    replacement of tiny strings can destroy ordinary evidence.  The optional
    high-confidence registry is restricted to recognizable credential formats;
    live SQL credentials never use that exception and must be at least 32
    characters before they can reach this class.
    """

    def __init__(
        self,
        secret_values: Sequence[str] = (),
        high_confidence_secret_values: Sequence[str] = (),
        private_paths: Mapping[str, str] | None = None,
    ) -> None:
        replacements: dict[bytes, bytes] = {}
        secret_patterns: list[bytes] = []
        for secret in secret_values:
            _require(isinstance(secret, str), "Secret redaction values must be strings")
            _require(bool(secret), "Secret redaction values must not be empty")
            _require(
                len(secret) >= GENERIC_SECRET_MINIMUM_LENGTH,
                "Generic secret redaction values must be at least eight characters",
            )
            encoded_secret = secret.encode("utf-8")
            replacements[encoded_secret] = REDACTED_CREDENTIAL.encode("utf-8")
            secret_patterns.append(encoded_secret)
        for secret in high_confidence_secret_values:
            _require(isinstance(secret, str) and bool(secret), "High-confidence secret values must not be empty")
            _require(
                bool(
                    re.fullmatch(r"sk-(?:proj-)?[A-Za-z0-9_-]{12,}", secret)
                    or re.fullmatch(r"(?i:(?:Bearer|Basic)\s+\S{8,})", secret)
                    or re.fullmatch(r"PG(?:XQZ|YQZ)A7a[A-Za-z0-9]+", secret)
                    or re.fullmatch(r"Pg!9aA[A-Za-z0-9_-]{20,}", secret)
                ),
                "High-confidence secret value does not match an approved credential format",
            )
            encoded_secret = secret.encode("utf-8")
            replacements[encoded_secret] = REDACTED_CREDENTIAL.encode("utf-8")
            secret_patterns.append(encoded_secret)

        path_replacements: dict[str, str] = {str(REPO_ROOT): REDACTED_REPO_ROOT}
        user_profile = os.environ.get("USERPROFILE")
        if user_profile:
            path_replacements[user_profile] = REDACTED_USER_PROFILE
        if private_paths:
            path_replacements.update(private_paths)
        for source, replacement in path_replacements.items():
            if source:
                replacements[source.encode("utf-8")] = replacement.encode("utf-8")
                replacements[source.replace("\\", "/").encode("utf-8")] = replacement.encode("utf-8")

        self._replacements = tuple(
            sorted(replacements.items(), key=lambda item: len(item[0]), reverse=True)
        )
        self._secret_patterns = tuple(sorted(set(secret_patterns), key=len, reverse=True))

    def __repr__(self) -> str:
        return f"SecretRedactor(pattern_count={len(self._replacements)})"

    def contains_secret_text(self, value: str) -> bool:
        encoded = value.encode("utf-8", errors="ignore")
        return any(pattern in encoded for pattern in self._secret_patterns)

    def contains_prohibited_credential_text(self, value: str) -> bool:
        return (
            self.contains_secret_text(value)
            or bool(re.search(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{12,}\b", value))
            or bool(re.search(r"(?i)\bAuthorization\s*:\s*(?:Bearer|Basic)\s+\S+", value))
            or bool(re.search(r"PG(?:XQZ|YQZ)A7a[A-Za-z0-9]+", value))
            or bool(re.search(r"Pg!9aA[A-Za-z0-9_-]{20,}", value))
        )

    def redact_bytes(self, value: bytes) -> bytes:
        clean = value
        for pattern, replacement in self._replacements:
            clean = clean.replace(pattern, replacement)
        return clean

    def redact_text(self, value: str) -> str:
        clean = self.redact_bytes(value.encode("utf-8", errors="replace")).decode("utf-8", errors="replace")
        clean = re.sub(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{12,}\b", REDACTED_CREDENTIAL, clean)
        clean = re.sub(r"(?i)\bAuthorization\s*:\s*(?:Bearer|Basic)\s+\S+", "Authorization: <REDACTED>", clean)
        clean = re.sub(r"PG(?:XQZ|YQZ)A7a[A-Za-z0-9]+", REDACTED_CREDENTIAL, clean)
        clean = re.sub(r"Pg!9aA[A-Za-z0-9_-]{20,}", REDACTED_CREDENTIAL, clean)
        return clean

    def redact_json_value(self, value: Any) -> Any:
        if isinstance(value, str):
            return self.redact_text(value)
        if isinstance(value, Mapping):
            return {self.redact_text(str(key)): self.redact_json_value(item) for key, item in value.items()}
        if isinstance(value, list):
            return [self.redact_json_value(item) for item in value]
        if isinstance(value, tuple):
            return [self.redact_json_value(item) for item in value]
        return value

    def stream(self) -> "StreamingExactRedactor":
        return StreamingExactRedactor(self._replacements)


class StreamingExactRedactor:
    """Redact exact byte sequences even when split across read chunks."""

    def __init__(self, replacements: Sequence[tuple[bytes, bytes]]) -> None:
        self._replacements = tuple(replacements)
        self._pending = b""

    def _earliest_match(self) -> tuple[int, int, bytes] | None:
        winner: tuple[int, int, bytes] | None = None
        for pattern, replacement in self._replacements:
            position = self._pending.find(pattern)
            if position < 0:
                continue
            candidate = (position, len(pattern), replacement)
            if winner is None or position < winner[0] or (position == winner[0] and len(pattern) > winner[1]):
                winner = candidate
        if winner is not None:
            position, matched_length, _replacement = winner
            suffix = self._pending[position:]
            # A complete shorter secret may also be the prefix of a longer
            # registered secret split at this chunk boundary.  Defer the match
            # until the next chunk proves or disproves the longer alternative.
            if any(
                len(pattern) > matched_length
                and len(suffix) < len(pattern)
                and pattern.startswith(suffix)
                for pattern, _ in self._replacements
            ):
                return None
        return winner

    def _longest_possible_suffix(self) -> int:
        longest = 0
        for pattern, _ in self._replacements:
            maximum = min(len(pattern) - 1, len(self._pending))
            for size in range(maximum, longest, -1):
                if self._pending.endswith(pattern[:size]):
                    longest = size
                    break
        return longest

    def feed(self, chunk: bytes) -> bytes:
        if not chunk:
            return b""
        self._pending += chunk
        output = bytearray()
        while self._pending:
            match = self._earliest_match()
            if match is not None:
                position, length, replacement = match
                output.extend(self._pending[:position])
                output.extend(replacement)
                self._pending = self._pending[position + length :]
                continue
            keep = self._longest_possible_suffix()
            emit_length = len(self._pending) - keep
            if emit_length:
                output.extend(self._pending[:emit_length])
                self._pending = self._pending[emit_length:]
            break
        return bytes(output)

    def finish(self) -> bytes:
        output = self._pending
        self._pending = b""
        for pattern, replacement in self._replacements:
            output = output.replace(pattern, replacement)
        return output


class PopenLike(Protocol):
    stdout: BinaryIO | None
    stderr: BinaryIO | None
    returncode: int | None

    def wait(self, timeout: float | None = None) -> int: ...

    def terminate(self) -> None: ...

    def kill(self) -> None: ...


class ProcessLauncher(Protocol):
    def popen(self, argv: Sequence[str], *, cwd: Path, env: Mapping[str, str]) -> PopenLike: ...


class SubprocessLauncher:
    """The real launcher.  The offline entry point never instantiates or calls it."""

    def popen(self, argv: Sequence[str], *, cwd: Path, env: Mapping[str, str]) -> subprocess.Popen[bytes]:
        creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        return subprocess.Popen(
            list(argv),
            cwd=cwd,
            env=dict(env),
            shell=False,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            bufsize=0,
            creationflags=creationflags,
        )


@dataclass(frozen=True)
class LiveExecutionAuthorization:
    """Non-secret checkpoint capability for the separate fixed R4D entry point."""

    checkpoint_status: str

    def __post_init__(self) -> None:
        _require(
            self.checkpoint_status == "PRESENT_MATCHED",
            "Live execution authorization checkpoint is not matched",
        )


class DurableCommandRunner:
    """Write-first, streaming command capture with atomic two-stage results."""

    def __init__(
        self,
        evidence_root: Path,
        *,
        launcher: ProcessLauncher | None = None,
        json_store: AtomicJsonStore | None = None,
        stream_chunk_size: int = 64 * 1024,
        termination_grace_seconds: float = 2.0,
        stream_join_seconds: float = 5.0,
        live_authorization: LiveExecutionAuthorization | None = None,
    ) -> None:
        self.evidence_root = _reject_existing_link_components(
            evidence_root,
            error_type=EvidencePersistenceError,
        )
        if self.evidence_root.exists():
            _require(self.evidence_root.is_dir(), "Evidence root is not a directory", EvidencePersistenceError)
        self.commands_root = self.evidence_root / "commands"
        self.launcher = launcher if launcher is not None else SubprocessLauncher()
        self.json_store = json_store if json_store is not None else AtomicJsonStore()
        self.stream_chunk_size = stream_chunk_size
        self.termination_grace_seconds = termination_grace_seconds
        self.stream_join_seconds = stream_join_seconds
        self.live_authorization = live_authorization
        self.evidence_mode = (
            "LIVE_DISPOSABLE_SQLSERVER"
            if live_authorization is not None
            else "OFFLINE_TEST"
        )
        self._sequence = 0
        self._sequence_lock = threading.Lock()
        _require(self.stream_chunk_size > 0, "Stream chunk size must be positive")

    def _new_command_directory(self) -> tuple[str, Path]:
        _reject_existing_link_components(self.evidence_root, error_type=EvidencePersistenceError)
        self.commands_root.mkdir(parents=True, exist_ok=True)
        _reject_existing_link_components(self.commands_root, error_type=EvidencePersistenceError)
        with self._sequence_lock:
            self._sequence += 1
            sequence = self._sequence
        command_id = f"cmd-{sequence:06d}-{uuid.uuid4().hex}"
        _require(bool(_COMMAND_ID_RE.fullmatch(command_id)), "Generated command ID invariant failed")
        directory = self.commands_root / command_id
        directory.mkdir(exist_ok=False)
        _reject_existing_link_components(directory, error_type=EvidencePersistenceError)
        return command_id, directory

    def _relative_evidence_path(self, path: Path) -> str:
        try:
            return path.resolve().relative_to(self.evidence_root).as_posix()
        except ValueError as exc:
            raise EvidencePersistenceError("Evidence path escaped the command root") from exc

    def _execution_working_directory(self, spec: CommandSpec) -> Path:
        if spec.working_directory == REDACTED_REPO_ROOT:
            return REPO_ROOT
        _require(
            spec.working_directory == "<TEMPORARY_TEST_DIRECTORY>",
            "Unknown working-directory token",
            EvidencePersistenceError,
        )
        return self.evidence_root

    @staticmethod
    def _sync_output(handle: BinaryIO) -> None:
        handle.flush()
        os.fsync(handle.fileno())

    @staticmethod
    def _open_output_files(stdout_path: Path, stderr_path: Path) -> tuple[BinaryIO, BinaryIO]:
        stdout_handle: BinaryIO | None = None
        try:
            stdout_handle = stdout_path.open("xb", buffering=0)
            stderr_handle = stderr_path.open("xb", buffering=0)
            return stdout_handle, stderr_handle
        except Exception:
            if stdout_handle is not None:
                try:
                    stdout_handle.close()
                except Exception:
                    pass
            raise

    def _pump(
        self,
        source: BinaryIO,
        destination: BinaryIO,
        redactor: StreamingExactRedactor,
        errors: list[str],
        stream_name: str,
        lock: threading.Lock,
    ) -> None:
        try:
            while True:
                chunk = source.read(self.stream_chunk_size)
                if not chunk:
                    break
                retained = redactor.feed(chunk)
                if retained:
                    destination.write(retained)
                    destination.flush()
            tail = redactor.finish()
            if tail:
                destination.write(tail)
                destination.flush()
        except Exception as exc:
            with lock:
                errors.append(f"{stream_name}:{type(exc).__name__}")

    def _base_result(
        self,
        *,
        command_id: str,
        process_launched: bool,
        exit_code: int | None,
        finish_timestamp: str,
        elapsed_ms: int,
        timed_out: bool,
        stdout_path: Path,
        stderr_path: Path,
        expected_output_type: str,
        classification: str,
        launch_exception: Mapping[str, str] | None,
        termination: str,
    ) -> dict[str, Any]:
        return {
            "schema_version": "1.1",
            "artifact_type": "RESULT",
            "record_state": "CAPTURE_COMPLETE_PARSE_PENDING",
            "evidence_mode": self.evidence_mode,
            "live_execution_observed": (
                self.evidence_mode == "LIVE_DISPOSABLE_SQLSERVER"
                and process_launched
            ),
            "command_id": command_id,
            "process_launched": process_launched,
            "exit_code": exit_code,
            "finished_at": finish_timestamp,
            "elapsed_ms": elapsed_ms,
            "timed_out": timed_out,
            "termination": termination,
            "stdout_path": self._relative_evidence_path(stdout_path),
            "stderr_path": self._relative_evidence_path(stderr_path),
            "stdout_byte_count": stdout_path.stat().st_size,
            "stderr_byte_count": stderr_path.stat().st_size,
            "stdout_sha256": sha256_file(stdout_path),
            "stderr_sha256": sha256_file(stderr_path),
            "expected_output_type": expected_output_type,
            "parser_status": "PENDING",
            "parser_result": None,
            "failure_classification": classification,
            "launch_exception": dict(launch_exception) if launch_exception is not None else None,
            "credential_redaction_applied": True,
            "sensitive_values_retained": False,
        }

    def _outcome(
        self,
        command_id: str,
        directory: Path,
        result: Mapping[str, Any],
        parser_result: ParserResult | None,
    ) -> CommandOutcome:
        return CommandOutcome(
            command_id=command_id,
            command_directory=directory,
            command_path=directory / "command.json",
            result_path=directory / "result.json",
            stdout_path=directory / "stdout.txt",
            stderr_path=directory / "stderr.txt",
            result=dict(result),
            parser_result=parser_result,
        )

    def run(
        self,
        spec: CommandSpec,
        *,
        process_environment: Mapping[str, str],
        secret_values: Sequence[str] = (),
        private_paths: Mapping[str, str] | None = None,
        parser: Callable[[Path, Path], ParserResult] | None = None,
        raise_on_nonzero: bool = True,
    ) -> CommandOutcome:
        """Run a fixed command and persist evidence before interpreting/raising."""

        if self.live_authorization is not None:
            _require(
                spec.executable_identity == "docker",
                "Live command runner accepts only fixed Docker command specifications",
            )
        _require(all(isinstance(value, str) for value in process_environment.values()), "Child environment values must be strings")
        sensitive_environment_values = tuple(
            value
            for name, value in process_environment.items()
            if re.search(r"(?:^|_)(?:PASSWORD|SECRET|TOKEN|KEY)(?:_|$)", name.upper()) and value
        )
        automatic_private_paths = {str(self.evidence_root): "<EVIDENCE_ROOT>"}
        if private_paths:
            automatic_private_paths.update(private_paths)
        if "MSSQL_SA_PASSWORD" in process_environment:
            _require(
                len(process_environment["MSSQL_SA_PASSWORD"])
                >= LIVE_SQL_CREDENTIAL_MINIMUM_LENGTH,
                "Live SQL credential is shorter than the fixed 32-character minimum",
            )
        redactor = SecretRedactor(
            (*secret_values, *sensitive_environment_values),
            private_paths=automatic_private_paths,
        )
        _require(
            set(spec.environment_names) == set(process_environment.keys()),
            "Recorded environment names differ from the supplied child environment",
        )
        policy = output_policy_for(spec.expected_output_type)
        if spec.expected_output_type == SNAPSHOT_OUTPUT_TYPE:
            _require(parser is None, "Snapshot commands use only the fixed internal sentinel parser")
            effective_parser: Callable[[Path, Path], ParserResult] | None = lambda stdout, stderr: parse_snapshot_output(
                stdout,
                stderr,
                expected_table=spec.snapshot_table,
            )
        elif spec.expected_output_type == "SCALAR_RESULT":
            _require(parser is None, "Scalar commands use only the fixed scalar parser")
            effective_parser = parse_scalar_output
        elif spec.expected_output_type == "AUTHENTICATION_SMOKE":
            _require(parser is None, "Authentication commands use only the fixed smoke parser")
            effective_parser = parse_authentication_smoke_output
        else:
            effective_parser = parser
        command_id, directory = self._new_command_directory()
        command_path = directory / "command.json"
        result_path = directory / "result.json"
        stdout_path = directory / "stdout.txt"
        stderr_path = directory / "stderr.txt"
        started_at = utc_now()
        monotonic_started = time.perf_counter_ns()

        if spec.query_material is not None and spec.expected_output_type == SNAPSHOT_OUTPUT_TYPE:
            self.json_store.atomic_write_bytes(directory / "query.sql", spec.query_material)

        sanitized_argv = [redactor.redact_text(item) for item in spec.argv]
        credential_in_argv = any(redactor.contains_prohibited_credential_text(item) for item in spec.argv)
        command_record = {
            "schema_version": "1.1",
            "artifact_type": "COMMAND",
            "record_state": "READY_TO_LAUNCH",
            "evidence_mode": self.evidence_mode,
            "live_execution_authorized": self.live_authorization is not None,
            "command_id": command_id,
            "logical_operation": spec.logical_operation,
            "case_id": spec.case_id,
            "snapshot_table": spec.snapshot_table,
            "query_identity": spec.query.record(redactor),
            "sanitized_argv": sanitized_argv,
            "executable": {
                "identity": {
                    "test-fake": "TEST_FAKE",
                    "docker": "DOCKER",
                }[spec.executable_identity],
                "path": (
                    "<REPOSITORY_PYTHON>"
                    if spec.executable_identity == "test-fake" and spec.argv[0] != "<OFFLINE_TEST_FAKE>"
                    else sanitized_argv[0]
                ),
                "variant": {
                    "test-fake": "TEST_FAKE",
                    "docker": "DOCKER_CLI",
                }[spec.executable_identity],
            },
            "environment_variable_names": sorted(spec.environment_names),
            "working_directory": spec.working_directory,
            "started_at": started_at,
            "expected_output_type": spec.expected_output_type,
            "timeout_ms": max(1, int(round(spec.timeout_seconds * 1000))),
            "credential_redaction_applied": True,
            "sensitive_values_retained": False,
        }
        validate_runtime_record(command_record)
        self.json_store.atomic_write_json(command_path, command_record)

        # Both files exist and are open before any process-launch attempt.
        try:
            stdout_handle, stderr_handle = self._open_output_files(stdout_path, stderr_path)
        except Exception as exc:
            for path in (stdout_path, stderr_path):
                if not path.exists():
                    self.json_store.atomic_write_bytes(path, b"")
            failed = self._base_result(
                command_id=command_id,
                process_launched=False,
                exit_code=None,
                finish_timestamp=utc_now(),
                elapsed_ms=max(0, (time.perf_counter_ns() - monotonic_started) // 1_000_000),
                timed_out=False,
                stdout_path=stdout_path,
                stderr_path=stderr_path,
                expected_output_type=spec.expected_output_type,
                classification="EVIDENCE_WRITE_FAILED",
                launch_exception={
                    "exception_type": type(exc).__name__,
                    "sanitized_message": redactor.redact_text(str(exc)) or "Output evidence file could not be opened.",
                },
                termination="LAUNCH_FAILED",
            )
            failed["record_state"] = "FINAL"
            failed["parser_status"] = "NOT_APPLICABLE"
            validate_runtime_record(failed)
            self.json_store.atomic_write_json(result_path, failed)
            outcome = self._outcome(command_id, directory, failed, None)
            raise DurableCommandError(
                f"Durable command failed: {command_id} (EVIDENCE_WRITE_FAILED)",
                outcome,
            ) from exc

        process: PopenLike | None = None
        launch_exception: dict[str, str] | None = None
        exit_code: int | None = None
        timed_out = False
        wait_failed = False
        termination_action = "NONE"
        stream_errors: list[str] = []
        stream_error_lock = threading.Lock()
        threads: list[threading.Thread] = []
        process_classification = "PROCESS_LAUNCH_EXCEPTION"

        try:
            if credential_in_argv:
                process_classification = "CREDENTIAL_IN_ARGV"
                launch_exception = {
                    "exception_type": "CredentialBoundaryError",
                    "sanitized_message": "A credential value was present in process argv; launch was refused.",
                }
            elif (
                spec.executable_identity != "test-fake"
                and self.live_authorization is None
            ):
                process_classification = "OFFLINE_EXECUTABLE_REFUSED"
                launch_exception = {
                    "exception_type": "OfflineExecutionRefused",
                    "sanitized_message": "The offline runtime entry point refuses Docker and sqlcmd process launch.",
                }
            elif spec.argv[0] == "<OFFLINE_TEST_FAKE>" and isinstance(self.launcher, SubprocessLauncher):
                process_classification = "OFFLINE_EXECUTABLE_REFUSED"
                launch_exception = {
                    "exception_type": "OfflineExecutionRefused",
                    "sanitized_message": "The fixed fake executable token requires an injected offline process adapter.",
                }
            else:
                try:
                    process = self.launcher.popen(
                        spec.argv,
                        cwd=self._execution_working_directory(spec),
                        env=process_environment,
                    )
                except Exception as exc:
                    launch_exception = {
                        "exception_type": type(exc).__name__,
                        "sanitized_message": redactor.redact_text(str(exc))
                        or "Process launch failed without an operating-system message.",
                    }
                    process_classification = "PROCESS_LAUNCH_EXCEPTION"

                if process is not None:
                    if process.stdout is None or process.stderr is None:
                        stream_errors.append("launcher:missing_pipe")
                    else:
                        for source, destination, name in (
                            (process.stdout, stdout_handle, "stdout"),
                            (process.stderr, stderr_handle, "stderr"),
                        ):
                            thread = threading.Thread(
                                target=self._pump,
                                args=(source, destination, redactor.stream(), stream_errors, name, stream_error_lock),
                                daemon=False,
                            )
                            thread.start()
                            threads.append(thread)

                    try:
                        exit_code = process.wait(timeout=spec.timeout_seconds)
                    except subprocess.TimeoutExpired:
                        timed_out = True
                        termination_action = "TERMINATE"
                        try:
                            process.terminate()
                            exit_code = process.wait(timeout=self.termination_grace_seconds)
                        except Exception:
                            termination_action = "KILL"
                            try:
                                process.kill()
                                exit_code = process.wait(timeout=self.termination_grace_seconds)
                            except Exception as exc:
                                termination_action = "KILL_REAP_FAILED"
                                launch_exception = {
                                    "exception_type": type(exc).__name__,
                                    "sanitized_message": redactor.redact_text(str(exc))
                                    or "Timed-out process termination or reap failed without an operating-system message.",
                                }
                    except Exception as exc:
                        wait_failed = True
                        process_classification = "PROCESS_WAIT_FAILED"
                        launch_exception = {
                            "exception_type": type(exc).__name__,
                            "sanitized_message": redactor.redact_text(str(exc))
                            or "Process wait failed without an operating-system message.",
                        }
                        try:
                            process.kill()
                            termination_action = "KILL_AFTER_WAIT_FAILURE"
                            exit_code = process.wait(timeout=self.termination_grace_seconds)
                        except Exception:
                            termination_action = "KILL_REAP_FAILED"

                    for thread in threads:
                        thread.join(timeout=self.stream_join_seconds)
                    if any(thread.is_alive() for thread in threads):
                        stream_errors.append("stream:drain_timeout")
                        for source in (process.stdout, process.stderr):
                            if source is not None:
                                try:
                                    source.close()
                                except Exception:
                                    pass
                        for thread in threads:
                            thread.join(timeout=self.stream_join_seconds)

                    # Incomplete stream evidence takes classification priority;
                    # timeout/wait lifecycle facts remain in their dedicated
                    # fields and a wait exception remains in launch_exception.
                    if stream_errors:
                        process_classification = "OUTPUT_CAPTURE_FAILED"
                    elif wait_failed:
                        process_classification = "PROCESS_WAIT_FAILED"
                    elif timed_out:
                        process_classification = "PROCESS_TIMEOUT"
                    elif exit_code == 0:
                        process_classification = "NONE"
                    else:
                        process_classification = "PROCESS_EXIT_NONZERO"
        finally:
            output_finalize_errors: list[str] = []
            for name, handle in (("stdout", stdout_handle), ("stderr", stderr_handle)):
                try:
                    self._sync_output(handle)
                except Exception as exc:
                    output_finalize_errors.append(f"{name}:sync:{type(exc).__name__}")
                try:
                    handle.close()
                except Exception as exc:
                    output_finalize_errors.append(f"{name}:close:{type(exc).__name__}")
            if output_finalize_errors:
                # Preserve a launch/wait exception: the durable-capture contract requires that its
                # original Python type and sanitized message survive even when
                # output finalization also fails. A pure finalization failure
                # still receives its own sanitized exception record.
                if launch_exception is None:
                    launch_exception = {
                        "exception_type": "OutputFinalizationError",
                        "sanitized_message": "One or more output evidence files could not be flushed or closed safely.",
                    }

        finished_at = utc_now()
        elapsed_ms = max(0, (time.perf_counter_ns() - monotonic_started) // 1_000_000)
        result_classification = (
            "EVIDENCE_WRITE_FAILED" if output_finalize_errors else process_classification
        )
        if (
            result_classification == "NONE"
            and policy.stdout_requirement == "REQUIRED_NONEMPTY"
            and stdout_path.stat().st_size == 0
        ):
            result_classification = "OUTPUT_CAPTURE_FAILED"
        if process is None:
            termination = "LAUNCH_FAILED"
        elif termination_action == "TERMINATE" and exit_code is not None:
            termination = "TERMINATED"
        elif termination_action in {"KILL", "KILL_AFTER_WAIT_FAILURE"} and exit_code is not None:
            termination = "KILLED"
        elif termination_action == "KILL_REAP_FAILED" or (wait_failed and exit_code is None):
            termination = "UNKNOWN"
        elif timed_out:
            termination = "UNKNOWN"
        elif exit_code is not None:
            termination = "EXITED"
        else:
            termination = "UNKNOWN"
        result = self._base_result(
            command_id=command_id,
            process_launched=process is not None,
            exit_code=exit_code,
            finish_timestamp=finished_at,
            elapsed_ms=elapsed_ms,
            timed_out=timed_out,
            stdout_path=stdout_path,
            stderr_path=stderr_path,
            expected_output_type=spec.expected_output_type,
            classification=result_classification,
            launch_exception=launch_exception,
            termination=termination,
        )

        # Revision 1 is durable before parsing output or raising any command error.
        validate_runtime_record(result)
        self.json_store.atomic_write_json(result_path, result)

        parser_result: ParserResult | None = None
        final_classification = result_classification
        if result_classification == "NONE" and effective_parser is not None:
            try:
                candidate = effective_parser(stdout_path, stderr_path)
                if not isinstance(candidate, ParserResult):
                    raise TypeError("Parser callback did not return ParserResult")
                parser_result = candidate
                if parser_result.status not in {"PASS", "FAIL"}:
                    raise ValueError("Parser callback returned an invalid status")
                if parser_result.status == "PASS" and parser_result.failure_classification != "NONE":
                    raise ValueError("Successful parser result has a failure classification")
                if (
                    parser_result.status == "FAIL"
                    and parser_result.failure_classification not in PARSER_FAILURE_CLASSIFICATIONS
                ):
                    raise ValueError("Failed parser result has an unknown classification")
                if not isinstance(parser_result.details, Mapping):
                    raise TypeError("Parser result details are not an object")
                json.dumps(dict(parser_result.details), ensure_ascii=False, allow_nan=False)
            except SnapshotParseError as exc:
                parser_result = ParserResult(
                    status="FAIL",
                    failure_classification=exc.classification,
                    details={"sanitized_message": redactor.redact_text(str(exc))},
                )
            except Exception as exc:
                parser_result = ParserResult(
                    status="FAIL",
                    failure_classification="PARSER_EXCEPTION",
                    details={
                        "exception_type": type(exc).__name__,
                        "sanitized_message": redactor.redact_text(str(exc)),
                    },
                )
            if parser_result.status != "PASS":
                final_classification = parser_result.failure_classification

        final = dict(result)
        final["record_state"] = "FINAL"
        final["parser_status"] = (
            ("SUCCESS" if parser_result.status == "PASS" else "FAILED")
            if parser_result is not None
            else "NOT_APPLICABLE"
        )
        final["parser_result"] = (
            redactor.redact_json_value(parser_result.record())
            if parser_result is not None
            else None
        )
        final["failure_classification"] = final_classification
        validate_runtime_record(final)
        self.json_store.atomic_write_json(result_path, final)
        outcome = self._outcome(command_id, directory, final, parser_result)

        should_raise = (
            credential_in_argv
            or result_classification in {"PROCESS_LAUNCH_EXCEPTION", "PROCESS_WAIT_FAILED", "PROCESS_TIMEOUT", "OUTPUT_CAPTURE_FAILED", "OFFLINE_EXECUTABLE_REFUSED", "EVIDENCE_WRITE_FAILED"}
            or (parser_result is not None and parser_result.status != "PASS")
            or (raise_on_nonzero and exit_code not in {0, None})
        )
        if should_raise:
            raise DurableCommandError(
                f"Durable command failed: {command_id} ({final_classification})",
                outcome,
            )
        return outcome


def _read_output(source: Path | bytes | str) -> bytes:
    if isinstance(source, Path):
        return source.read_bytes()
    if isinstance(source, bytes):
        return source
    if isinstance(source, str):
        return source.encode("utf-8")
    raise SnapshotParseError("SNAPSHOT_OUTPUT_TYPE_INVALID", "Snapshot output source has an invalid type")


def _decode_command_text(
    source: Path | bytes | str,
    description: str,
    failure_classification: str,
) -> str:
    payload = _read_output(source)
    try:
        return payload.decode("utf-8-sig", errors="strict")
    except UnicodeDecodeError as exc:
        raise SnapshotParseError(
            failure_classification,
            f"{description} is not valid UTF-8",
        ) from exc


def parse_scalar_output(
    stdout_source: Path | bytes | str,
    stderr_source: Path | bytes | str = b"",
) -> ParserResult:
    """Parse one retained integer scalar for contract pre/postconditions."""

    stdout_text = _decode_command_text(
        stdout_source,
        "Scalar stdout",
        "SCALAR_STDOUT_ENCODING_INVALID",
    )
    stderr_text = _decode_command_text(
        stderr_source,
        "Scalar stderr",
        "SCALAR_STDERR_ENCODING_INVALID",
    )
    if stderr_text.strip():
        raise SnapshotParseError(
            "SCALAR_STDERR_UNEXPECTED",
            "Scalar precondition or postcondition command produced unexpected stderr",
        )
    rendered = stdout_text.strip()
    if not rendered:
        raise SnapshotParseError("SCALAR_OUTPUT_EMPTY", "Scalar command stdout is blank")
    if not re.fullmatch(r"[+-]?[0-9]+", rendered):
        raise SnapshotParseError(
            "SCALAR_OUTPUT_INVALID",
            "Scalar command stdout is not exactly one base-10 integer",
        )
    value = int(rendered, 10)
    return ParserResult(
        status="PASS",
        failure_classification="NONE",
        details={"scalar_value": value},
        parsed_value=value,
    )


AUTHENTICATION_SMOKE_EXPECTED = "PRODGUARD_AUTHENTICATION_OK"


def parse_authentication_smoke_output(
    stdout_source: Path | bytes | str,
    stderr_source: Path | bytes | str = b"",
) -> ParserResult:
    """Require the one fixed authentication-smoke response token."""

    stdout_text = _decode_command_text(
        stdout_source,
        "Authentication stdout",
        "AUTHENTICATION_STDOUT_ENCODING_INVALID",
    )
    stderr_text = _decode_command_text(
        stderr_source,
        "Authentication stderr",
        "AUTHENTICATION_STDERR_ENCODING_INVALID",
    )
    if stderr_text.strip():
        raise SnapshotParseError(
            "AUTHENTICATION_STDERR_UNEXPECTED",
            "Authentication smoke command produced unexpected stderr",
        )
    rendered = stdout_text.strip()
    if not rendered:
        raise SnapshotParseError(
            "AUTHENTICATION_OUTPUT_EMPTY",
            "Authentication smoke stdout is blank",
        )
    if rendered != AUTHENTICATION_SMOKE_EXPECTED:
        raise SnapshotParseError(
            "AUTHENTICATION_OUTPUT_MISMATCH",
            "Authentication smoke stdout did not match the fixed result",
        )
    return ParserResult(
        status="PASS",
        failure_classification="NONE",
        details={"authentication_identity_category": "SA_DISPOSABLE_SYNTHETIC_CONTAINER_ONLY"},
        parsed_value=rendered,
    )


def parse_snapshot_output(
    stdout_source: Path | bytes | str,
    stderr_source: Path | bytes | str = b"",
    *,
    expected_table: str | None = None,
) -> ParserResult:
    """Parse one fail-closed hex envelope carrying UTF-16LE JSON bytes."""

    stdout_bytes = _read_output(stdout_source)
    stderr_bytes = _read_output(stderr_source)
    if not stdout_bytes.strip():
        raise SnapshotParseError("SNAPSHOT_OUTPUT_EMPTY", "Snapshot stdout is blank")
    try:
        stdout_text = stdout_bytes.decode("utf-8-sig", errors="strict")
    except UnicodeDecodeError as exc:
        raise SnapshotParseError(
            "SNAPSHOT_STDOUT_ENCODING_INVALID",
            "Snapshot stdout transport is not valid UTF-8/ASCII",
        ) from exc
    try:
        stderr_text = stderr_bytes.decode("utf-8-sig", errors="strict")
    except UnicodeDecodeError as exc:
        raise SnapshotParseError(
            "SNAPSHOT_STDERR_ENCODING_INVALID",
            "Snapshot stderr transport is not valid UTF-8/ASCII",
        ) from exc
    if stderr_text.strip():
        raise SnapshotParseError("SNAPSHOT_STDERR_UNEXPECTED", "Snapshot command produced unexpected stderr")

    begin_count = stdout_text.count(SNAPSHOT_BEGIN)
    end_count = stdout_text.count(SNAPSHOT_END)
    if begin_count == 0 or end_count == 0:
        raise SnapshotParseError("SNAPSHOT_SENTINEL_MISSING", "Snapshot sentinel is missing")
    if begin_count != 1 or end_count != 1:
        raise SnapshotParseError("SNAPSHOT_SENTINEL_AMBIGUOUS", "Snapshot sentinel is duplicated")

    begin_position = stdout_text.index(SNAPSHOT_BEGIN)
    end_position = stdout_text.index(SNAPSHOT_END)
    if begin_position >= end_position:
        raise SnapshotParseError("SNAPSHOT_SENTINEL_ORDER_INVALID", "Snapshot sentinel order is invalid")

    prefix = stdout_text[:begin_position]
    suffix = stdout_text[end_position + len(SNAPSHOT_END) :]
    if prefix.strip() or suffix.strip():
        raise SnapshotParseError(
            "SNAPSHOT_UNEXPECTED_SURROUNDING_OUTPUT",
            "Snapshot stdout contains an unexpected additional result or message",
        )

    wrapped = stdout_text[begin_position + len(SNAPSHOT_BEGIN) : end_position]
    if not wrapped.strip():
        raise SnapshotParseError("SNAPSHOT_PAYLOAD_EMPTY", "Snapshot hexadecimal payload is blank")
    if re.search(r"[^0-9A-Fa-f \t\r\n\f\v]", wrapped):
        raise SnapshotParseError(
            "SNAPSHOT_HEX_INVALID",
            "Snapshot hexadecimal payload contains a non-whitespace, non-hexadecimal character",
        )
    normalized_hex = re.sub(r"[ \t\r\n\f\v]+", "", wrapped).upper()
    if not normalized_hex:
        raise SnapshotParseError("SNAPSHOT_PAYLOAD_EMPTY", "Snapshot hexadecimal payload is blank")
    if len(normalized_hex) % 2:
        raise SnapshotParseError(
            "SNAPSHOT_HEX_ODD_LENGTH",
            "Snapshot hexadecimal payload has an odd number of digits",
        )
    try:
        payload_bytes = bytes.fromhex(normalized_hex)
    except ValueError as exc:  # defensive; the explicit alphabet check owns this class
        raise SnapshotParseError("SNAPSHOT_HEX_INVALID", "Snapshot hexadecimal payload is invalid") from exc
    try:
        payload = payload_bytes.decode("utf-16-le", errors="strict")
    except UnicodeDecodeError as exc:
        raise SnapshotParseError(
            "SNAPSHOT_UTF16LE_INVALID",
            "Snapshot hexadecimal payload is not valid UTF-16LE",
        ) from exc
    try:
        rows = json.loads(
            payload,
            object_pairs_hook=_strict_pairs,
            parse_constant=_reject_json_constant,
        )
    except json.JSONDecodeError as exc:
        classification = (
            "SNAPSHOT_JSON_TRUNCATED"
            if exc.pos >= max(0, len(payload) - 1) or exc.msg.startswith("Unterminated")
            else "SNAPSHOT_JSON_INVALID"
        )
        message = (
            "Snapshot sentinel payload is truncated JSON"
            if classification == "SNAPSHOT_JSON_TRUNCATED"
            else "Snapshot sentinel payload is invalid JSON"
        )
        raise SnapshotParseError(classification, message) from exc
    except CorpusBoundaryError as exc:
        raise SnapshotParseError("SNAPSHOT_JSON_INVALID", "Snapshot sentinel payload is invalid JSON") from exc
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise SnapshotParseError("SNAPSHOT_SHAPE_INVALID", "Snapshot JSON must be an array of objects")

    if expected_table is not None:
        _require(expected_table in TABLE_CATALOG, "Expected snapshot table is outside the fixed catalog", CorpusBoundaryError)
        issue = _snapshot_rows_issue(rows, TABLE_CATALOG[expected_table])
        if issue is not None:
            raise SnapshotParseError(*issue)

    canonical = canonicalize_rows(rows)
    return ParserResult(
        status="PASS",
        failure_classification="NONE",
        details={
            "row_count": len(rows),
            "canonical_sha256": sha256_bytes(canonical),
            "begin_sentinel_count": begin_count,
            "end_sentinel_count": end_count,
            "transport_encoding": "HEX_UTF16LE",
            "hex_case_normalization": "UPPERCASE",
            "payload_byte_count": len(payload_bytes),
        },
        parsed_value=rows,
    )


def materialize_snapshot_query(
    command_directory: Path,
    table_name: str,
    *,
    json_store: AtomicJsonStore | None = None,
) -> QueryIdentity:
    """Write deterministic query.sql inside a pre-created command directory."""

    _require(command_directory.is_dir(), "Snapshot command directory does not exist", EvidencePersistenceError)
    query = generate_snapshot_query(table_name)
    encoded = query.encode("utf-8")
    destination = command_directory / "query.sql"
    (json_store if json_store is not None else AtomicJsonStore()).atomic_write_bytes(destination, encoded)
    return QueryIdentity(
        purpose=f"SNAPSHOT_{table_name}",
        source_kind="GENERATED_FILE",
        sha256=sha256_bytes(encoded),
        text=query,
        path="query.sql",
    )


def build_snapshot_state_record(
    *,
    case_id: str,
    capture_phase: str,
    table_name: str,
    rows: Sequence[Mapping[str, Any]],
    query_sha256: str,
    command_id: str,
    source_stdout_path: str,
    evidence_mode: str = "OFFLINE_TEST",
    sql_server_version: str | None = None,
    captured_at: str | None = None,
) -> dict[str, Any]:
    """Build and schema-check snapshot metadata without replacing raw output."""

    _require(case_id in PENDING_CASE_IDS, "Snapshot case is outside the fixed pending set")
    _require(
        table_name in CASE_SNAPSHOT_TABLES[case_id],
        "Snapshot table is outside the fixed case mapping",
    )
    _require(
        capture_phase in {"PRE_STATE", "FIRST_POST_STATE", "SECOND_POST_STATE"},
        "Snapshot capture phase is invalid",
    )
    _require(bool(_COMMAND_ID_RE.fullmatch(command_id)), "Snapshot command ID is invalid")
    _require(
        source_stdout_path == f"commands/{command_id}/stdout.txt",
        "Snapshot stdout path is not bound to its command ID",
    )
    expected_query_sha256 = sha256_bytes(generate_snapshot_query(table_name).encode("utf-8"))
    _require(query_sha256 == expected_query_sha256, "Snapshot query SHA-256 differs from the fixed query")

    definition = TABLE_CATALOG[table_name]
    retained_rows: list[dict[str, Any]] = []
    expected_columns = set(definition.columns)
    for row in rows:
        _require(isinstance(row, Mapping), "Snapshot state row is not an object")
        retained = dict(row)
        _require(set(retained) == expected_columns, "Snapshot state row columns differ from the fixed table")
        retained_rows.append(retained)
    issue = _snapshot_rows_issue(retained_rows, definition)
    _require(issue is None, issue[1] if issue is not None else "Snapshot state rows are valid")

    _require(
        evidence_mode in {"OFFLINE_TEST", "LIVE_DISPOSABLE_SQLSERVER"},
        "Snapshot evidence mode is invalid",
    )
    if evidence_mode == "OFFLINE_TEST":
        _require(sql_server_version is None, "Offline snapshot cannot claim a SQL Server version")
    else:
        _require(
            isinstance(sql_server_version, str) and bool(sql_server_version.strip()),
            "Live snapshot evidence requires a retained SQL Server version",
        )

    record = {
        "schema_version": "1.1",
        "artifact_type": "SNAPSHOT_STATE",
        "evidence_mode": evidence_mode,
        "live_sql_server_observation": evidence_mode == "LIVE_DISPOSABLE_SQLSERVER",
        "case_id": case_id,
        "capture_phase": capture_phase,
        "table_name": table_name,
        "ordered_columns": list(definition.columns),
        "stable_key_columns": list(definition.key_columns),
        "row_count": len(retained_rows),
        "rows": retained_rows,
        "canonicalization": {
            "encoding": "UTF-8",
            "array_order": "SQL_SERVER_ORDER_BY_PRESERVED",
            "object_key_order": "LEXICOGRAPHIC",
            "separators": [",", ":"],
            "preserve_json_types": True,
        },
        "canonical_json_sha256": canonical_sha256(retained_rows),
        "query_sha256": query_sha256,
        "command_id": command_id,
        "source_stdout_path": source_stdout_path,
        "sql_server_version": sql_server_version,
        "captured_at": captured_at if captured_at is not None else utc_now(),
    }
    validate_runtime_record(record)
    return record


SQLCMD_RELEVANT_OPTIONS: Mapping[str, str] = MappingProxyType(
    {
        "server_S": "-S",
        "user_U": "-U",
        "database_d": "-d",
        "trust_certificate_C": "-C",
        "abort_on_error_b": "-b",
        "stderr_routing_r1": "-r",
        "login_timeout_l": "-l",
        "query_timeout_t": "-t",
        "headers_h": "-h",
        "width_w": "-w",
        "variable_width_y": "-y",
        "input_file_i": "-i",
    }
)


def _decode_probe_output(payload: bytes, description: str) -> str:
    try:
        return payload.decode("utf-8-sig", errors="strict")
    except UnicodeDecodeError as exc:
        raise RuntimeHarnessError(f"{description} is not valid UTF-8") from exc


def _sqlcmd_option_is_listed(help_text: str, option: str) -> bool:
    if option == "-r":
        # The fixed ODBC template emits the compact -r1 form, so generic -r
        # presence is insufficient evidence; the retained help must expose the
        # documented 0/1 value domain.
        return bool(re.search(r"(?<![A-Za-z0-9])-r\s*\[\s*0\s*\|\s*1\s*\]", help_text))
    return bool(re.search(rf"(?<![A-Za-z0-9]){re.escape(option)}(?=$|[\s,=\[<])", help_text))


def build_sqlcmd_identity_record(
    *,
    probe_output: bytes,
    probe_command_id: str,
    probe_output_path: str,
    evidence_mode: str = "OFFLINE_TEST",
    captured_at: str | None = None,
) -> dict[str, Any]:
    """Classify retained probe output; never infer the variant from its path."""

    _require(bool(_COMMAND_ID_RE.fullmatch(probe_command_id)), "sqlcmd probe command ID is invalid")
    _require(
        probe_output_path == f"commands/{probe_command_id}/stdout.txt",
        "sqlcmd probe output path is not bound to its command ID",
    )
    _require(
        evidence_mode in {"OFFLINE_TEST", "LIVE_DISPOSABLE_SQLSERVER"},
        "sqlcmd identity evidence mode is invalid",
    )
    _require(bool(probe_output), "sqlcmd identity probe output is empty")
    help_text = _decode_probe_output(probe_output, "sqlcmd help/version output")
    combined = help_text.casefold()
    odbc_marker = (
        "sql server command line tool" in combined
        or "odbc driver" in combined
    )
    go_marker = (
        "go-sqlcmd" in combined
        or "github.com/microsoft/go-sqlcmd" in combined
        or "sqlcmd (go" in combined
    )
    if odbc_marker == go_marker:
        variant = "UNKNOWN"
    else:
        variant = "ODBC" if odbc_marker else "GO"
    supported_options = {
        name: _sqlcmd_option_is_listed(help_text, option)
        for name, option in SQLCMD_RELEVANT_OPTIONS.items()
    }
    record = {
        "schema_version": "1.1",
        "artifact_type": "SQLCMD_IDENTITY",
        "evidence_mode": evidence_mode,
        "live_probe_observation": evidence_mode == "LIVE_DISPOSABLE_SQLSERVER",
        "probe_status": (
            "OBSERVED" if evidence_mode == "LIVE_DISPOSABLE_SQLSERVER" else "SIMULATED"
        ),
        "executable_path": FUTURE_SQLCMD_PATH,
        "variant": variant,
        "probe_command_id": probe_command_id,
        "probe_output_path": probe_output_path,
        "probe_output_sha256": sha256_bytes(probe_output),
        "version_evidence_source": "COMPLETE_HELP_OUTPUT",
        "supported_options": supported_options,
        "password_argument_used": False,
        "trim_and_variable_width_combined": False,
        "captured_at": captured_at if captured_at is not None else utc_now(),
    }
    validate_runtime_record(record)
    return record


def require_sqlcmd_identity_ready(record: Mapping[str, Any]) -> None:
    """Fail closed before cases if a future live identity probe is incomplete."""

    validate_runtime_record(record)
    _require(record.get("evidence_mode") == "LIVE_DISPOSABLE_SQLSERVER", "sqlcmd identity is not live evidence")
    _require(record.get("live_probe_observation") is True, "sqlcmd live probe was not observed")
    _require(record.get("probe_status") == "OBSERVED", "sqlcmd identity probe did not pass")
    _require(record.get("variant") == "ODBC", "Fixed sqlcmd argv requires the observed ODBC variant")
    supported = record.get("supported_options")
    _require(isinstance(supported, Mapping) and all(supported.get(name) is True for name in SQLCMD_RELEVANT_OPTIONS), "Required sqlcmd option support is incomplete")


@dataclass(frozen=True)
class FixedCorpusCase:
    case_id: str
    ordinal: int
    script_path: Path
    contract_path: Path
    seed_path: Path
    ground_truth_path: Path
    schema_path: Path


class FixedCorpusCatalog:
    """Load only the one repository-local draft manifest and pending case set."""

    @staticmethod
    def _is_link_or_reparse_point(path: Path) -> bool:
        try:
            if path.is_symlink():
                return True
            is_junction = getattr(os.path, "isjunction", None)
            if is_junction is not None and is_junction(path):
                return True
            attributes = getattr(path.lstat(), "st_file_attributes", 0)
            return bool(attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))
        except OSError as exc:
            raise CorpusBoundaryError("Fixed manifest path cannot be inspected safely") from exc

    @classmethod
    def _reject_linked_ancestors(cls, path: Path) -> None:
        try:
            relative = path.relative_to(REPO_ROOT)
        except ValueError as exc:
            raise CorpusBoundaryError("Fixed manifest path is outside the repository") from exc
        current = REPO_ROOT
        _require(not cls._is_link_or_reparse_point(current), "Repository root is a link or reparse point", CorpusBoundaryError)
        for component in relative.parts:
            current = current / component
            _require(
                not cls._is_link_or_reparse_point(current),
                "Fixed manifest path has a linked or reparse-point ancestor",
                CorpusBoundaryError,
            )

    @classmethod
    def resolve_draft_path(cls, relative: str) -> Path:
        _require(isinstance(relative, str) and bool(relative), "Fixed manifest path is invalid", CorpusBoundaryError)
        path = Path(relative)
        _require(not path.is_absolute(), "Fixed manifest path is absolute", CorpusBoundaryError)
        _require(not path.drive and not path.anchor, "Fixed manifest path has a drive or anchor", CorpusBoundaryError)
        _require(".." not in path.parts, "Fixed manifest path traverses", CorpusBoundaryError)
        _require(path.parts[:2] == ("evals", "draft"), "Fixed manifest path is outside evals/draft", CorpusBoundaryError)
        unresolved = REPO_ROOT / path
        cls._reject_linked_ancestors(unresolved)
        resolved = unresolved.resolve()
        try:
            resolved.relative_to(DRAFT_ROOT)
        except ValueError as exc:
            raise CorpusBoundaryError("Fixed manifest path escaped evals/draft") from exc
        _require(resolved.is_file(), "Fixed manifest artifact is missing", CorpusBoundaryError)
        return resolved

    @classmethod
    def load_fixed(cls) -> tuple[FixedCorpusCase, ...]:
        _require(SCRIPT_PATH == (DRAFT_ROOT / "validation" / "validate_runtime.py").resolve(), "Runtime harness location is not fixed", CorpusBoundaryError)
        _require(
            bool(_SHA256_RE.fullmatch(FIXED_CORPUS_NORMALIZED_SHA256)),
            "Fixed corpus integrity digest is not pinned",
            CorpusBoundaryError,
        )
        _require(
            _fixed_corpus_normalized_sha256() == FIXED_CORPUS_NORMALIZED_SHA256,
            "Fixed corpus content differs from the pinned integrity digest",
            CorpusBoundaryError,
        )
        fixed_manifest_path = cls.resolve_draft_path("evals/draft/manifest.yaml")
        _require(fixed_manifest_path == MANIFEST_PATH.resolve(), "Runtime manifest identity drifted", CorpusBoundaryError)
        manifest = read_strict_json(fixed_manifest_path)
        _require(manifest.get("status") == "DRAFT_UNREVIEWED", "Manifest is not DRAFT_UNREVIEWED", CorpusBoundaryError)
        _require(manifest.get("frozen") is False, "Manifest is frozen", CorpusBoundaryError)
        entries = manifest.get("cases")
        _require(isinstance(entries, list) and len(entries) == 12, "Manifest must contain exactly twelve cases", CorpusBoundaryError)
        for entry in entries:
            _require(isinstance(entry, dict), "Manifest case entry is not an object", CorpusBoundaryError)
            _require(isinstance(entry.get("case_id"), str), "Manifest case ID is invalid", CorpusBoundaryError)
            _require(isinstance(entry.get("ordinal"), int), "Manifest case ordinal is invalid", CorpusBoundaryError)
        ordered_all = sorted(entries, key=lambda item: item["ordinal"])
        _require(
            tuple((entry["case_id"], entry["ordinal"]) for entry in ordered_all)
            == tuple((f"case_{ordinal:02d}", ordinal) for ordinal in range(1, 13)),
            "Manifest case identities or ordinals differ from the fixed twelve",
            CorpusBoundaryError,
        )
        pending = [entry for entry in entries if entry.get("execution_validation") == "PENDING"]
        _require(tuple(entry.get("case_id") for entry in sorted(pending, key=lambda item: item.get("ordinal"))) == PENDING_CASE_IDS, "Pending case set differs from the fixed nine", CorpusBoundaryError)

        cases: list[FixedCorpusCase] = []
        for entry in sorted(pending, key=lambda item: item["ordinal"]):
            case_id = entry["case_id"]
            _require(case_id in PENDING_CASE_IDS, "Unexpected pending case", CorpusBoundaryError)
            expected_artifacts = EXPECTED_CASE_ARTIFACTS[case_id]
            for manifest_key, expected_relative in expected_artifacts.items():
                _require(
                    entry.get(manifest_key) == expected_relative,
                    f"{case_id} {manifest_key} differs from the fixed corpus identity",
                    CorpusBoundaryError,
                )
            paths = {
                "script": cls.resolve_draft_path(entry["script_path"]),
                "contract": cls.resolve_draft_path(entry["contract_path"]),
                "seed": cls.resolve_draft_path(entry["seed_path"]),
                "ground_truth": cls.resolve_draft_path(entry["ground_truth_path"]),
                "schema": cls.resolve_draft_path(entry["schema_path"]),
            }
            truth = read_strict_json(paths["ground_truth"])
            _require(truth.get("status") == "DRAFT_UNREVIEWED", "Ground-truth label is not DRAFT_UNREVIEWED", CorpusBoundaryError)
            _require(truth.get("execution", {}).get("execution_validation") == "PENDING", "Ground-truth execution status is not PENDING", CorpusBoundaryError)
            contract = read_strict_json(paths["contract"])
            target_tables = contract.get("scope", {}).get("target_tables")
            _require(
                isinstance(target_tables, list)
                and tuple(target_tables) == CASE_SNAPSHOT_TABLES[case_id],
                f"{case_id} contract target tables differ from the fixed snapshot mapping",
                CorpusBoundaryError,
            )
            cases.append(
                FixedCorpusCase(
                    case_id=case_id,
                    ordinal=int(entry["ordinal"]),
                    script_path=paths["script"],
                    contract_path=paths["contract"],
                    seed_path=paths["seed"],
                    ground_truth_path=paths["ground_truth"],
                    schema_path=paths["schema"],
                )
            )
        return tuple(cases)


def _resolve_evidence_reference(evidence_root: Path, relative: str) -> Path:
    _require(
        isinstance(relative, str) and bool(relative),
        "Runtime evidence reference is invalid",
        EvidencePersistenceError,
    )
    candidate_relative = Path(relative)
    _require(
        not candidate_relative.is_absolute()
        and not candidate_relative.drive
        and not candidate_relative.anchor
        and ".." not in candidate_relative.parts,
        "Runtime evidence reference escapes its evidence root",
        EvidencePersistenceError,
    )
    root = _reject_existing_link_components(
        evidence_root,
        error_type=EvidencePersistenceError,
    )
    candidate = _reject_existing_link_components(
        root / candidate_relative,
        error_type=EvidencePersistenceError,
    )
    try:
        candidate.resolve().relative_to(root.resolve())
    except ValueError as exc:
        raise EvidencePersistenceError(
            "Runtime evidence reference escaped its evidence root"
        ) from exc
    _require(
        candidate.is_file(),
        "Runtime evidence reference is missing",
        EvidencePersistenceError,
    )
    return candidate


def build_sql_error_observation(
    stderr_source: Path | bytes,
) -> dict[str, Any]:
    """Extract deterministic SQL Server error identities from retained stderr."""

    payload = stderr_source.read_bytes() if isinstance(stderr_source, Path) else stderr_source
    _require(isinstance(payload, bytes), "SQL error stderr source is invalid", EvidencePersistenceError)
    try:
        text = payload.decode("utf-8-sig", errors="strict")
    except UnicodeDecodeError as exc:
        raise EvidencePersistenceError("SQL error stderr is not valid UTF-8") from exc
    message_headers = re.findall(
        r"(?im)^\s*Msg\s+([0-9]+)\s*,\s*Level\s+([0-9]+)\s*,",
        text,
    )
    error_numbers = list(dict.fromkeys(int(value[0]) for value in message_headers))
    error_levels = list(dict.fromkeys(int(value[1]) for value in message_headers))
    constraint_names = list(
        dict.fromkeys(
            value
            for value in re.findall(
                r"(?i)\bconstraint\s+['\"]([A-Za-z0-9_.-]+)['\"]",
                text,
            )
        )
    )
    return {
        "error_numbers": error_numbers,
        "error_levels": error_levels,
        "constraint_names": constraint_names,
        "stderr_sha256": sha256_bytes(payload),
    }


def build_expected_sql_error_comparison(
    case_id: str,
    stderr_source: Path | bytes,
) -> dict[str, Any]:
    """Replay one fixed, block-scoped SQL Server error signature."""

    expected = EXPECTED_SQL_ERRORS.get(case_id)
    _require(
        expected is not None,
        "Case has no fixed expected SQL error signature",
        EvidencePersistenceError,
    )
    payload = stderr_source.read_bytes() if isinstance(stderr_source, Path) else stderr_source
    _require(isinstance(payload, bytes), "SQL error stderr source is invalid", EvidencePersistenceError)
    try:
        text = payload.decode("utf-8-sig", errors="strict")
    except UnicodeDecodeError as exc:
        raise EvidencePersistenceError("SQL error stderr is not valid UTF-8") from exc
    observation = build_sql_error_observation(payload)
    blocks = re.finditer(
        r"(?ims)^\s*Msg\s+([0-9]+)\s*,\s*Level\s+([0-9]+)\s*,.*?"
        r"(?=^\s*Msg\s+[0-9]+\s*,\s*Level\s+[0-9]+\s*,|\Z)",
        text,
    )
    expected_number = int(expected["number"])
    expected_level = int(expected["level"])
    required_fragments = tuple(str(value) for value in expected["fragments"])
    matched = any(
        int(block.group(1)) == expected_number
        and int(block.group(2)) == expected_level
        and all(fragment.casefold() in block.group(0).casefold() for fragment in required_fragments)
        for block in blocks
    )
    return {
        "expected_error_number": expected_number,
        "expected_error_level": expected_level,
        "expected_constraint_name": str(expected["constraint"]),
        "required_message_fragments": list(required_fragments),
        "observed_error_numbers": observation["error_numbers"],
        "observed_error_levels": observation["error_levels"],
        "observed_constraint_names": observation["constraint_names"],
        "stderr_sha256": observation["stderr_sha256"],
        "comparison_status": "MATCHED" if matched else "MISMATCHED",
    }


def _load_case_bound_support_record(
    evidence_root: Path,
    relative: str,
    *,
    case_id: str,
) -> dict[str, Any]:
    path = _resolve_evidence_reference(evidence_root, relative)
    record = read_strict_json(path)
    artifact_type = record.get("artifact_type")
    if artifact_type in {
        "COMMAND",
        "RESULT",
        "SNAPSHOT_STATE",
        "SQLCMD_IDENTITY",
        "AUTHENTICATION_RESULT",
        "SQL_SERVER_IDENTITY",
        "CONDITION_RESULT",
        "STATE_DIFF",
        "EXPECTED_SQL_ERROR_COMPARISON",
        "SUBMITTED_SCRIPT_BINDING",
        "CASE_RUNTIME_VALIDATION",
    }:
        if artifact_type in {"COMMAND", "RESULT"}:
            record = AtomicJsonStore.load_complete(path)
        else:
            validate_runtime_record(record)
    if artifact_type == "RESULT":
        command = AtomicJsonStore.load_complete(path.parent / "command.json")
        _require(
            command.get("case_id") == case_id,
            "Referenced command result belongs to another case",
            EvidencePersistenceError,
        )
    elif artifact_type not in {
        "SQLCMD_IDENTITY",
        "AUTHENTICATION_RESULT",
        "SQL_SERVER_IDENTITY",
    }:
        _require(
            record.get("case_id") == case_id,
            "Referenced runtime evidence belongs to another case",
            EvidencePersistenceError,
        )
    return record


def canonical_docker_control_environment_names(
    environment_names: object,
) -> tuple[str, ...]:
    """Validate truthful Docker control-environment provenance against policy.

    The recorded list is intentionally not compared with the replay host.  It
    must be the canonical, sorted set actually used by the command; required
    base names are always present, optional names come only from the fixed host
    allowlist, and SQL Server environment names are forbidden for control
    commands.
    """

    _require(
        isinstance(environment_names, list)
        and all(isinstance(name, str) for name in environment_names),
        "Docker control environment provenance is not a string array",
        EvidencePersistenceError,
    )
    try:
        canonical = FutureCommandFactory._fixed_environment_names(
            tuple(environment_names),
            require_sql_server_values=False,
        )
    except RuntimeHarnessError as exc:
        raise EvidencePersistenceError(
            "Docker control environment provenance violates the fixed allowlist"
        ) from exc
    _require(
        tuple(environment_names) == canonical,
        "Docker control environment provenance is not sorted and unique",
        EvidencePersistenceError,
    )
    return canonical


def validate_readiness_evidence_bundle(
    record: Mapping[str, Any],
    evidence_root: Path,
) -> None:
    """Validate a final readiness summary and every retained polling attempt."""

    validate_runtime_record(record)
    _require(
        record.get("artifact_type") == "READINESS_RESULT",
        "Readiness evidence root is not a readiness result",
        EvidencePersistenceError,
    )
    attempt_paths = tuple(str(value) for value in record["attempt_record_paths"])
    interpretations: list[str] = []

    for attempt_number, relative in enumerate(attempt_paths, start=1):
        _require(
            relative == f"run/readiness/attempt-{attempt_number:03d}.json",
            "Readiness attempt path is not in fixed sequential order",
            EvidencePersistenceError,
        )
        attempt_path = _resolve_evidence_reference(evidence_root, relative)
        attempt = read_strict_json(attempt_path)
        validate_runtime_record(attempt)
        _require(
            attempt.get("artifact_type") == "READINESS_ATTEMPT"
            and attempt.get("attempt_number") == attempt_number,
            "Readiness attempt identity is inconsistent",
            EvidencePersistenceError,
        )

        command_path = _resolve_evidence_reference(
            evidence_root, str(attempt["command_record"])
        )
        result_path = _resolve_evidence_reference(
            evidence_root, str(attempt["result_record"])
        )
        command = AtomicJsonStore.load_complete(command_path)
        result = AtomicJsonStore.load_complete(result_path)
        _require(
            command_path.name == "command.json"
            and result_path.name == "result.json"
            and command_path.parent == result_path.parent,
            "Readiness attempt companions are not one command/result pair",
            EvidencePersistenceError,
        )
        _require(
            command.get("command_id") == result.get("command_id")
            and command.get("logical_operation")
            == FutureCommandFactory.READINESS_LOGICAL_OPERATION
            and command.get("sanitized_argv")
            == list(FutureCommandFactory.readiness_argv())
            and command.get("case_id") is None
            and command.get("snapshot_table") is None
            and command.get("expected_output_type") == "NONE"
            and command.get("timeout_ms")
            == FutureCommandFactory.CONTROL_TIMEOUT_SECONDS * 1000,
            "Readiness attempt is not bound to the fixed polling command",
            EvidencePersistenceError,
        )
        query = command.get("query_identity")
        _require(
            isinstance(query, Mapping)
            and query.get("purpose")
            == FutureCommandFactory.READINESS_QUERY_PURPOSE
            and query.get("source_kind") == "NONE",
            "Readiness attempt has the wrong fixed command purpose",
            EvidencePersistenceError,
        )
        canonical_docker_control_environment_names(
            command.get("environment_variable_names")
        )

        stdout_path = _resolve_evidence_reference(
            evidence_root, str(result["stdout_path"])
        )
        stderr_path = _resolve_evidence_reference(
            evidence_root, str(result["stderr_path"])
        )
        stdout_bytes = stdout_path.stat().st_size
        stderr_bytes = stderr_path.stat().st_size
        _require(
            result.get("record_state") == "FINAL"
            and result.get("evidence_mode") == "LIVE_DISPOSABLE_SQLSERVER"
            and result.get("expected_output_type") == "NONE"
            and result.get("stdout_byte_count") == stdout_bytes
            and result.get("stderr_byte_count") == stderr_bytes
            and result.get("stdout_sha256") == sha256_file(stdout_path)
            and result.get("stderr_sha256") == sha256_file(stderr_path),
            "Readiness attempt retained-stream provenance is inconsistent",
            EvidencePersistenceError,
        )
        _require(
            attempt.get("started_at") == command.get("started_at")
            and attempt.get("finished_at") == result.get("finished_at")
            and attempt.get("exit_code") == result.get("exit_code")
            and attempt.get("stdout_byte_count") == stdout_bytes
            and attempt.get("stderr_byte_count") == stderr_bytes
            and attempt.get("process_failure_classification")
            == result.get("failure_classification"),
            "Readiness attempt does not faithfully copy its process evidence",
            EvidencePersistenceError,
        )

        clean_process = (
            result.get("process_launched") is True
            and result.get("live_execution_observed") is True
            and result.get("termination") == "EXITED"
            and result.get("timed_out") is False
            and result.get("parser_status") == "NOT_APPLICABLE"
            and result.get("parser_result") is None
            and result.get("launch_exception") is None
            and stderr_bytes == 0
        )
        valid_not_ready = (
            clean_process
            and result.get("exit_code") == 1
            and result.get("failure_classification") == "PROCESS_EXIT_NONZERO"
        )
        valid_ready = (
            clean_process
            and result.get("exit_code") == 0
            and result.get("failure_classification") == "NONE"
        )
        interpretation = str(attempt["interpretation"])
        _require(
            (interpretation == "NOT_READY" and valid_not_ready)
            or (interpretation == "READY" and valid_ready)
            or (
                interpretation == "FAILURE"
                and not valid_not_ready
                and not valid_ready
            ),
            "Readiness interpretation contradicts the complete process evidence",
            EvidencePersistenceError,
        )
        interpretations.append(interpretation)

    status = record.get("status")
    if status == "READY":
        _require(
            interpretations[-1] == "READY"
            and all(value == "NOT_READY" for value in interpretations[:-1])
            and record.get("ready_attempt_record") == attempt_paths[-1],
            "READY summary does not terminate one clean polling sequence",
            EvidencePersistenceError,
        )
    elif status == "READINESS_TIMEOUT":
        _require(
            len(interpretations) == FutureCommandFactory.READINESS_MAX_ATTEMPTS
            and all(value == "NOT_READY" for value in interpretations),
            "READINESS_TIMEOUT summary does not retain every clean attempt",
            EvidencePersistenceError,
        )
    else:
        _require(
            interpretations[-1] == "FAILURE"
            and all(value == "NOT_READY" for value in interpretations[:-1])
            and record.get("blocking_attempt_record") == attempt_paths[-1],
            "FAILURE summary does not terminate at its blocking attempt",
            EvidencePersistenceError,
        )


def validate_case_runtime_evidence_bundle(
    record: Mapping[str, Any],
    evidence_root: Path,
) -> None:
    """Dereference and validate one complete per-case runtime evidence bundle.

    JSON Schema validates the record shape.  This second layer proves that its
    referenced records exist under one evidence root, belong to the same case,
    are final/complete, and cover the fixed contract and snapshot phases.  It is
    intentionally never called by the R4C offline entry point.
    """

    validate_runtime_record(record)
    _require(
        record.get("artifact_type") == "CASE_RUNTIME_VALIDATION",
        "Evidence bundle root is not a case runtime validation record",
        EvidencePersistenceError,
    )
    case_id = str(record["case_id"])
    fixed_case = {
        item.case_id: item for item in FixedCorpusCatalog.load_fixed()
    }[case_id]
    contract = read_strict_json(fixed_case.contract_path)
    classification = record.get("runtime_classification")

    supporting_records: dict[str, Mapping[str, Any]] = {}
    for relative_value in record["supporting_artifact_paths"]:
        relative = str(relative_value)
        support_path = _resolve_evidence_reference(evidence_root, relative)
        _require(
            support_path.suffix.lower() in {".json", ".sql"},
            "Supporting evidence has an unapproved file type",
            EvidencePersistenceError,
        )
        if support_path.suffix.lower() == ".sql":
            _require(
                support_path.stat().st_size > 0,
                "Supporting staged SQL evidence is empty",
                EvidencePersistenceError,
            )
            continue
        if support_path.name in {"command.json", "result.json"}:
            support_record = AtomicJsonStore.load_complete(support_path)
        else:
            support_record = read_strict_json(support_path)
            support_artifact_type = support_record.get("artifact_type")
            if support_artifact_type in {
                "SNAPSHOT_STATE",
                "SQLCMD_IDENTITY",
                "AUTHENTICATION_RESULT",
                "SQL_SERVER_IDENTITY",
                "CONDITION_RESULT",
                "STATE_DIFF",
                "EXPECTED_SQL_ERROR_COMPARISON",
                "SUBMITTED_SCRIPT_BINDING",
                "CASE_RUNTIME_VALIDATION",
            }:
                validate_runtime_record(support_record)
            else:
                _require(
                    isinstance(support_record.get("record_type"), str)
                    and support_record.get("record_state") == "FINAL",
                    "Supporting JSON evidence is neither a runtime record nor final metadata",
                    EvidencePersistenceError,
                )
        support_case_id = support_record.get("case_id")
        _require(
            support_case_id is None or support_case_id == case_id,
            "Supporting evidence belongs to another case",
            EvidencePersistenceError,
        )
        supporting_records[relative] = support_record

    def load_declared_companion_pair(
        custom_record: Mapping[str, Any],
    ) -> tuple[Mapping[str, Any], Mapping[str, Any], Path, Path]:
        command_path = _resolve_evidence_reference(
            evidence_root, str(custom_record.get("command_record"))
        )
        result_path = _resolve_evidence_reference(
            evidence_root, str(custom_record.get("result_record"))
        )
        command = AtomicJsonStore.load_complete(command_path)
        result = AtomicJsonStore.load_complete(result_path)
        _require(
            command_path.name == "command.json"
            and result_path.name == "result.json"
            and command_path.parent == result_path.parent,
            "Custom evidence does not reference one companion command/result pair",
            EvidencePersistenceError,
        )
        return command, result, command_path, result_path

    if classification == "BLOCKED_BY_INFRASTRUCTURE":
        blocking_command_path = _resolve_evidence_reference(
            evidence_root,
            str(record["blocking_command_record"]),
        )
        blocking_result_path = _resolve_evidence_reference(
            evidence_root,
            str(record["blocking_evidence_record"]),
        )
        blocking_command = AtomicJsonStore.load_complete(blocking_command_path)
        blocking_result = AtomicJsonStore.load_complete(blocking_result_path)
        _require(
            blocking_command_path.name == "command.json"
            and blocking_result_path.name == "result.json"
            and blocking_command_path.parent == blocking_result_path.parent
            and blocking_command.get("case_id") in {None, case_id}
            and blocking_result.get("record_state") == "FINAL"
            and blocking_result.get("failure_classification") != "NONE",
            "Infrastructure-blocking references are not one failed command/result pair",
            EvidencePersistenceError,
        )
        return

    identity_path = _resolve_evidence_reference(
        evidence_root,
        str(record["sqlcmd_identity_record"]),
    )
    identity = read_strict_json(identity_path)
    validate_runtime_record(identity)
    _require(
        identity.get("artifact_type") == "SQLCMD_IDENTITY"
        and identity.get("evidence_mode") == "LIVE_DISPOSABLE_SQLSERVER"
        and identity.get("probe_status") == "OBSERVED"
        and identity.get("variant") == "ODBC",
        "Case runtime validation lacks an approved live sqlcmd identity record",
        EvidencePersistenceError,
    )
    require_sqlcmd_identity_ready(identity)
    probe_stdout = _resolve_evidence_reference(
        evidence_root,
        str(identity["probe_output_path"]),
    )
    probe_command = AtomicJsonStore.load_complete(
        probe_stdout.parent / "command.json"
    )
    probe_result = AtomicJsonStore.load_complete(
        probe_stdout.parent / "result.json"
    )
    probe_query = probe_command.get("query_identity")
    canonical_docker_control_environment_names(
        probe_command.get("environment_variable_names")
    )
    _require(
        sha256_file(probe_stdout) == identity.get("probe_output_sha256")
        and probe_command.get("command_id") == identity.get("probe_command_id")
        and probe_command.get("logical_operation") == "sqlcmd-identity"
        and probe_command.get("case_id") is None
        and probe_command.get("snapshot_table") is None
        and probe_command.get("sanitized_argv")
        == list(FutureCommandFactory.sqlcmd_help_argv())
        and probe_command.get("working_directory") == REDACTED_REPO_ROOT
        and probe_command.get("timeout_ms")
        == FutureCommandFactory.CONTROL_TIMEOUT_SECONDS * 1000
        and isinstance(probe_query, Mapping)
        and probe_query.get("source_kind") == "NONE"
        and probe_query.get("purpose") == "SQLCMD_IDENTITY"
        and probe_result.get("record_state") == "FINAL"
        and probe_result.get("evidence_mode") == "LIVE_DISPOSABLE_SQLSERVER"
        and probe_result.get("live_execution_observed") is True
        and probe_result.get("process_launched") is True
        and probe_result.get("termination") == "EXITED"
        and probe_result.get("exit_code") == 0
        and probe_result.get("timed_out") is False
        and probe_result.get("expected_output_type") == "SQLCMD_HELP"
        and probe_result.get("failure_classification") == "NONE",
        "sqlcmd identity is not bound to its complete fixed live command/result provenance",
        EvidencePersistenceError,
    )

    authentication = _load_case_bound_support_record(
        evidence_root,
        str(record["authentication_record"]),
        case_id=case_id,
    )
    auth_command, auth_result, _auth_command_path, _auth_result_path = (
        load_declared_companion_pair(authentication)
    )
    auth_parser = auth_result.get("parser_result")
    auth_details = (
        auth_parser.get("details") if isinstance(auth_parser, Mapping) else None
    )
    try:
        replayed_auth_parser = parse_authentication_smoke_output(
            _resolve_evidence_reference(
                evidence_root, str(auth_result.get("stdout_path"))
            ),
            _resolve_evidence_reference(
                evidence_root, str(auth_result.get("stderr_path"))
            ),
        ).record()
    except SnapshotParseError as exc:
        raise EvidencePersistenceError(
            "Authentication retained streams do not replay successfully"
        ) from exc
    _require(
        authentication.get("artifact_type") == "AUTHENTICATION_RESULT"
        and authentication.get("authentication_identity_category")
        == record.get("authentication_identity_category")
        and authentication.get("password_argument_used") is False
        and auth_command.get("logical_operation") == "authentication-smoke"
        and auth_command.get("case_id") is None
        and auth_command.get("expected_output_type") == "AUTHENTICATION_SMOKE"
        and auth_result.get("evidence_mode") == "LIVE_DISPOSABLE_SQLSERVER"
        and auth_result.get("failure_classification") == "NONE"
        and auth_result.get("parser_status") == "SUCCESS"
        and isinstance(auth_parser, Mapping)
        and auth_parser.get("status") == "PASS"
        and dict(auth_parser) == replayed_auth_parser
        and isinstance(auth_details, Mapping)
        and auth_details.get("authentication_identity_category")
        == record.get("authentication_identity_category"),
        "Authentication record is not bound to the fixed successful live smoke evidence",
        EvidencePersistenceError,
    )

    server_identity = _load_case_bound_support_record(
        evidence_root,
        str(record["sql_server_identity_record"]),
        case_id=case_id,
    )
    server_command, server_result, _server_command_path, _server_result_path = (
        load_declared_companion_pair(server_identity)
    )
    server_stdout = _resolve_evidence_reference(
        evidence_root, str(server_result.get("stdout_path"))
    )
    try:
        rendered_server_identity = server_stdout.read_bytes().decode(
            "utf-8-sig", errors="strict"
        ).strip()
    except UnicodeDecodeError as exc:
        raise EvidencePersistenceError(
            "SQL Server identity stdout is not valid UTF-8"
        ) from exc
    expected_server_identity = (
        SERVER_IDENTITY_BEGIN
        + str(server_identity.get("sql_server_version"))
        + "|"
        + str(server_identity.get("database_collation"))
        + SERVER_IDENTITY_END
    )
    _require(
        server_identity.get("artifact_type") == "SQL_SERVER_IDENTITY"
        and server_identity.get("sql_server_version")
        == record.get("sql_server_version")
        and server_identity.get("database_collation")
        == record.get("database_collation")
        and server_identity.get("stdout_sha256") == sha256_file(server_stdout)
        and rendered_server_identity == expected_server_identity
        and server_command.get("logical_operation") == "server-identity"
        and server_command.get("case_id") is None
        and server_command.get("expected_output_type") == "TEXT"
        and server_result.get("evidence_mode") == "LIVE_DISPOSABLE_SQLSERVER"
        and server_result.get("failure_classification") == "NONE",
        "SQL Server version/collation record is not bound to retained live identity evidence",
        EvidencePersistenceError,
    )

    expected_binding_checkpoints = ("PREEXECUTION", "FIRST_RUN", "SECOND_RUN")
    observed_binding_checkpoints: list[str] = []
    for binding_relative in record["submitted_script_binding_records"]:
        binding = _load_case_bound_support_record(
            evidence_root, str(binding_relative), case_id=case_id
        )
        binding_command, binding_result, _binding_command_path, _binding_result_path = (
            load_declared_companion_pair(binding)
        )
        binding_stdout = _resolve_evidence_reference(
            evidence_root, str(binding_result.get("stdout_path"))
        )
        try:
            binding_output = binding_stdout.read_bytes().decode(
                "utf-8-sig", errors="strict"
            ).strip()
        except UnicodeDecodeError as exc:
            raise EvidencePersistenceError(
                "Submitted-script binding stdout is not valid UTF-8"
            ) from exc
        expected_container_script = (
            f"{FUTURE_CONTAINER_ROOT}/cases/{case_id}/submitted.sql"
        )
        output_match = re.fullmatch(r"([a-f0-9]{64})\s+(.+)", binding_output)
        binding_query = binding_command.get("query_identity")
        _require(
            binding.get("artifact_type") == "SUBMITTED_SCRIPT_BINDING"
            and binding.get("comparison_status") == "MATCHED"
            and binding.get("expected_script_sha256") == record.get("script_sha256")
            and binding.get("observed_container_sha256") == record.get("script_sha256")
            and binding.get("stdout_sha256") == sha256_file(binding_stdout)
            and output_match is not None
            and output_match.group(1) == record.get("script_sha256")
            and output_match.group(2) == expected_container_script
            and binding_command.get("logical_operation") == "verify-submitted-hash"
            and binding_command.get("case_id") == case_id
            and binding_command.get("sanitized_argv")
            == [
                *FutureCommandFactory.docker_prefix(),
                "exec",
                FUTURE_CONTAINER_NAME,
                "sha256sum",
                "--",
                expected_container_script,
            ]
            and isinstance(binding_query, Mapping)
            and binding_query.get("source_kind") == "COMMITTED_FILE"
            and binding_query.get("query_file_path")
            == EXPECTED_CASE_ARTIFACTS[case_id]["script_path"]
            and binding_query.get("query_sha256") == record.get("script_sha256")
            and binding_result.get("evidence_mode") == "LIVE_DISPOSABLE_SQLSERVER"
            and binding_result.get("failure_classification") == "NONE"
            and binding_result.get("expected_output_type") == "TEXT",
            "Submitted-script binding is not backed by the fixed retained sha256sum evidence",
            EvidencePersistenceError,
        )
        observed_binding_checkpoints.append(str(binding.get("checkpoint")))
    _require(
        tuple(observed_binding_checkpoints) == expected_binding_checkpoints,
        "Submitted-script binding checkpoints are incomplete or out of order",
        EvidencePersistenceError,
    )

    expected_condition_ids = {
        "precondition_record_paths": tuple(
            item["id"] for item in contract.get("preconditions", [])
        ),
        "first_postcondition_record_paths": tuple(
            item["id"] for item in contract.get("postconditions", [])
        ),
        "second_postcondition_record_paths": tuple(
            item["id"] for item in contract.get("postconditions", [])
        ),
    }
    condition_phases = {
        "precondition_record_paths": "PRECONDITION",
        "first_postcondition_record_paths": "FIRST_POSTCONDITION",
        "second_postcondition_record_paths": "SECOND_POSTCONDITION",
    }
    for field_name, expected_ids in expected_condition_ids.items():
        observed_ids: list[str] = []
        for relative in record[field_name]:
            condition = _load_case_bound_support_record(
                evidence_root,
                relative,
                case_id=case_id,
            )
            _require(
                condition.get("artifact_type") == "CONDITION_RESULT"
                and condition.get("record_type") == "CONDITION_RESULT"
                and condition.get("phase") == condition_phases[field_name]
                and condition.get("record_state") == "FINAL"
                and condition.get("evidence_complete") is True,
                "Condition evidence is incomplete",
                EvidencePersistenceError,
            )
            observed_ids.append(str(condition.get("condition_id")))
            condition_command, condition_result, _condition_command_path, _condition_result_path = (
                load_declared_companion_pair(condition)
            )
            condition_parser = condition_result.get("parser_result")
            condition_details = (
                condition_parser.get("details")
                if isinstance(condition_parser, Mapping)
                else None
            )
            try:
                replayed_condition_parser = parse_scalar_output(
                    _resolve_evidence_reference(
                        evidence_root, str(condition_result.get("stdout_path"))
                    ),
                    _resolve_evidence_reference(
                        evidence_root, str(condition_result.get("stderr_path"))
                    ),
                ).record()
            except SnapshotParseError as exc:
                raise EvidencePersistenceError(
                    "Condition retained streams do not replay successfully"
                ) from exc
            _require(
                condition_command.get("logical_operation") == "condition-query"
                and condition_command.get("case_id") == case_id
                and condition_command.get("expected_output_type") == "SCALAR_RESULT"
                and condition_result.get("evidence_mode")
                == "LIVE_DISPOSABLE_SQLSERVER"
                and condition_result.get("failure_classification") == "NONE"
                and condition_result.get("parser_status") == "SUCCESS"
                and isinstance(condition_parser, Mapping)
                and condition_parser.get("status") == "PASS"
                and dict(condition_parser) == replayed_condition_parser
                and isinstance(condition_details, Mapping)
                and condition_details.get("scalar_value")
                == condition.get("observed_value"),
                "Condition result is not bound to its successful retained scalar command",
                EvidencePersistenceError,
            )
            if field_name == "precondition_record_paths":
                _require(
                    condition.get("comparison_status") == "MATCHED",
                    "A required precondition failed",
                    EvidencePersistenceError,
                )
            elif classification == "MATCHED":
                expected_status = EXPECTED_MATCHED_POSTCONDITION_STATUS[case_id][
                    condition_phases[field_name]
                ][str(condition.get("condition_id"))]
                _require(
                    condition.get("comparison_status") == expected_status,
                    "A matched runtime classification has an unexpected postcondition result",
                    EvidencePersistenceError,
                )
        _require(
            tuple(observed_ids) == expected_ids,
            "Condition evidence does not match the fixed contract order",
            EvidencePersistenceError,
        )

    expected_tables = set(CASE_SNAPSHOT_TABLES[case_id])
    snapshot_records_by_path: dict[str, Mapping[str, Any]] = {}
    for field_name, capture_phase in (
        ("pre_state_record_paths", "PRE_STATE"),
        ("first_post_state_record_paths", "FIRST_POST_STATE"),
        ("second_post_state_record_paths", "SECOND_POST_STATE"),
    ):
        observed_tables: set[str] = set()
        for relative in record[field_name]:
            snapshot = _load_case_bound_support_record(
                evidence_root,
                relative,
                case_id=case_id,
            )
            _require(
                snapshot.get("artifact_type") == "SNAPSHOT_STATE"
                and snapshot.get("capture_phase") == capture_phase
                and snapshot.get("evidence_mode") == "LIVE_DISPOSABLE_SQLSERVER"
                and snapshot.get("live_sql_server_observation") is True,
                "Snapshot evidence is incomplete or belongs to another capture phase",
                EvidencePersistenceError,
            )
            source_stdout = _resolve_evidence_reference(
                evidence_root,
                str(snapshot.get("source_stdout_path")),
            )
            _require(
                source_stdout.stat().st_size > 0,
                "Snapshot source stdout is empty",
                EvidencePersistenceError,
            )
            snapshot_command = AtomicJsonStore.load_complete(
                source_stdout.parent / "command.json"
            )
            snapshot_result = AtomicJsonStore.load_complete(
                source_stdout.parent / "result.json"
            )
            parser_result = snapshot_result.get("parser_result")
            parser_details = (
                parser_result.get("details")
                if isinstance(parser_result, Mapping)
                else None
            )
            _require(
                snapshot_command.get("case_id") == case_id
                and snapshot_command.get("snapshot_table")
                == snapshot.get("table_name")
                and snapshot_command.get("expected_output_type")
                == SNAPSHOT_OUTPUT_TYPE
                and snapshot_command.get("command_id")
                == snapshot.get("command_id")
                and snapshot_result.get("evidence_mode")
                == "LIVE_DISPOSABLE_SQLSERVER"
                and snapshot_result.get("live_execution_observed") is True
                and snapshot_result.get("process_launched") is True
                and snapshot_result.get("termination") == "EXITED"
                and snapshot_result.get("exit_code") == 0
                and snapshot_result.get("timed_out") is False
                and snapshot_result.get("failure_classification") == "NONE"
                and snapshot_result.get("parser_status") == "SUCCESS"
                and isinstance(parser_result, Mapping)
                and parser_result.get("status") == "PASS"
                and isinstance(parser_details, Mapping)
                and parser_details.get("row_count") == snapshot.get("row_count")
                and parser_details.get("canonical_sha256")
                == snapshot.get("canonical_json_sha256"),
                "Snapshot capture command/result evidence is incomplete or inconsistent",
                EvidencePersistenceError,
            )
            snapshot_records_by_path[str(relative)] = snapshot
            observed_tables.add(str(snapshot.get("table_name")))
        _require(
            observed_tables == expected_tables,
            "Snapshot evidence does not cover the fixed case tables exactly",
            EvidencePersistenceError,
        )

    submitted_script_relative = fixed_case.script_path.relative_to(
        REPO_ROOT
    ).as_posix()
    submitted_command_ids: list[str] = []
    for field_name, run_name, error_field_name in (
        ("first_run_command_record", "FIRST", "first_run_sql_error_record"),
        ("second_run_command_record", "SECOND", "second_run_sql_error_record"),
    ):
        command_path = _resolve_evidence_reference(
            evidence_root,
            str(record[field_name]),
        )
        command = AtomicJsonStore.load_complete(command_path)
        query_identity = command.get("query_identity")
        _require(
            command.get("artifact_type") == "COMMAND"
            and command.get("case_id") == case_id
            and command.get("sanitized_argv")
            == list(FutureCommandFactory.sqlcmd_submitted_script_argv(case_id))
            and "-Q" not in command.get("sanitized_argv", [])
            and command.get("logical_operation")
            == f"submitted-script-{run_name.lower()}"
            and command.get("expected_output_type") == "SUBMITTED_SCRIPT"
            and isinstance(query_identity, Mapping)
            and query_identity.get("source_kind") == "COMMITTED_FILE"
            and query_identity.get("query_file_path")
            == submitted_script_relative
            and query_identity.get("query_sha256")
            == sha256_bytes(fixed_case.script_path.read_bytes()),
            "Submitted-run command evidence is not bound to the fixed case",
            EvidencePersistenceError,
        )
        submitted_command_ids.append(str(command.get("command_id")))
        result = AtomicJsonStore.load_complete(command_path.parent / "result.json")
        _require(
            result.get("record_state") == "FINAL"
            and result.get("evidence_mode") == "LIVE_DISPOSABLE_SQLSERVER"
            and result.get("live_execution_observed") is True
            and result.get("process_launched") is True
            and result.get("termination") == "EXITED"
            and result.get("timed_out") is False
            and result.get("failure_classification")
            in {"NONE", "PROCESS_EXIT_NONZERO"},
            "Submitted-run result evidence is not a complete live SQL outcome",
            EvidencePersistenceError,
        )
        expected_error = EXPECTED_SQL_ERRORS.get(case_id)
        error_record_relative = record.get(error_field_name)
        if expected_error is not None:
            _require(
                result.get("failure_classification") == "PROCESS_EXIT_NONZERO"
                and isinstance(error_record_relative, str),
                "Expected-error submitted run lacks a nonzero result and comparison record",
                EvidencePersistenceError,
            )
            stderr_path = _resolve_evidence_reference(
                evidence_root,
                str(result["stderr_path"]),
            )
            error_comparison = _load_case_bound_support_record(
                evidence_root,
                str(error_record_relative),
                case_id=case_id,
            )
            replayed_comparison = build_expected_sql_error_comparison(
                case_id, stderr_path
            )
            declared_comparison = {
                key: error_comparison.get(key) for key in replayed_comparison
            }
            expected_result_relative = (
                command_path.parent / "result.json"
            ).relative_to(evidence_root).as_posix()
            _require(
                error_comparison.get("artifact_type")
                == "EXPECTED_SQL_ERROR_COMPARISON"
                and error_comparison.get("run") == run_name
                and error_comparison.get("command_record")
                == str(record[field_name])
                and error_comparison.get("result_record")
                == expected_result_relative
                and declared_comparison == replayed_comparison
                and error_comparison.get("comparison_status") == "MATCHED",
                "Submitted-run SQL error comparison differs from its retained block-scoped stderr signature",
                EvidencePersistenceError,
            )
        else:
            _require(
                result.get("failure_classification") == "NONE"
                and error_record_relative is None,
                "Non-error submitted run retains contradictory failure evidence",
                EvidencePersistenceError,
            )

    _require(
        len(submitted_command_ids) == 2
        and len(set(submitted_command_ids)) == 2,
        "Submitted first and second runs do not have distinct command identities",
        EvidencePersistenceError,
    )

    diff_records: dict[str, Mapping[str, Any]] = {}
    for field_name, run_name in (
        ("first_state_diff_record", "FIRST"),
        ("second_state_diff_record", "SECOND"),
    ):
        state_diff = _load_case_bound_support_record(
            evidence_root,
            str(record[field_name]),
            case_id=case_id,
        )
        _require(
            state_diff.get("artifact_type") == "STATE_DIFF"
            and state_diff.get("record_type") == "STATE_DIFF"
            and state_diff.get("run") == run_name
            and state_diff.get("record_state") == "FINAL"
            and state_diff.get("evidence_complete") is True,
            "State-diff evidence is incomplete",
            EvidencePersistenceError,
        )
        expected_before_paths = list(
            record[
                "pre_state_record_paths"
                if run_name == "FIRST"
                else "first_post_state_record_paths"
            ]
        )
        expected_after_paths = list(
            record[
                "first_post_state_record_paths"
                if run_name == "FIRST"
                else "second_post_state_record_paths"
            ]
        )
        pairs = state_diff.get("snapshot_pairs")
        table_diffs = state_diff.get("table_diffs")
        _require(
            isinstance(pairs, list)
            and isinstance(table_diffs, list)
            and state_diff.get("before_snapshot_paths") == expected_before_paths
            and state_diff.get("after_snapshot_paths") == expected_after_paths
            and [str(pair.get("before_snapshot_record")) for pair in pairs]
            == expected_before_paths
            and [str(pair.get("after_snapshot_record")) for pair in pairs]
            == expected_after_paths,
            "State-diff snapshot references differ from the case capture phases",
            EvidencePersistenceError,
        )
        for pair, table_diff in zip(pairs, table_diffs, strict=True):
            before_path = str(pair["before_snapshot_record"])
            after_path = str(pair["after_snapshot_record"])
            before_snapshot = snapshot_records_by_path[before_path]
            after_snapshot = snapshot_records_by_path[after_path]
            table_name = str(pair.get("table_name"))
            definition = TABLE_CATALOG[table_name]
            before_rows = before_snapshot.get("rows")
            after_rows = after_snapshot.get("rows")
            _require(
                isinstance(before_rows, list) and isinstance(after_rows, list),
                "State-diff referenced snapshot rows are invalid",
                EvidencePersistenceError,
            )

            def row_key(row: Mapping[str, Any]) -> tuple[Any, ...]:
                return tuple(row[column] for column in definition.key_columns)

            before_by_key = {row_key(row): dict(row) for row in before_rows}
            after_by_key = {row_key(row): dict(row) for row in after_rows}
            expected_added = [
                {"key": list(key), "after": after_by_key[key]}
                for key in after_by_key
                if key not in before_by_key
            ]
            expected_removed = [
                {"key": list(key), "before": before_by_key[key]}
                for key in before_by_key
                if key not in after_by_key
            ]
            expected_updated = [
                {
                    "key": list(key),
                    "before": before_by_key[key],
                    "after": after_by_key[key],
                }
                for key in before_by_key
                if key in after_by_key
                and before_by_key[key] != after_by_key[key]
            ]
            _require(
                table_name == before_snapshot.get("table_name")
                == after_snapshot.get("table_name")
                and pair.get("before_snapshot_sha256")
                == before_snapshot.get("canonical_json_sha256")
                and pair.get("after_snapshot_sha256")
                == after_snapshot.get("canonical_json_sha256")
                and table_diff.get("table_name") == table_name
                and table_diff.get("stable_key_columns")
                == list(definition.key_columns)
                and table_diff.get("before_sha256")
                == before_snapshot.get("canonical_json_sha256")
                and table_diff.get("after_sha256")
                == after_snapshot.get("canonical_json_sha256")
                and table_diff.get("added") == expected_added
                and table_diff.get("removed") == expected_removed
                and table_diff.get("updated") == expected_updated
                and table_diff.get("changed_row_count")
                == len(expected_added) + len(expected_removed) + len(expected_updated),
                "State-diff evidence differs from its referenced snapshot rows",
                EvidencePersistenceError,
            )
        diff_records[run_name] = state_diff

    second_state_changed = diff_records["SECOND"].get("state_changed") is True
    _require(
        record.get("idempotency_result")
        == ("MISMATCHED" if second_state_changed else "MATCHED"),
        "Case idempotency result contradicts the second-run state diff",
        EvidencePersistenceError,
    )


class FutureCommandFactory:
    """Inert, fixed argv builders for a future separately authorized phase."""

    SQLCMD_SNAPSHOT_OPTIONS = (
        "-S",
        "tcp:127.0.0.1,1433",
        "-U",
        FUTURE_SQL_IDENTITY,
        "-d",
        FUTURE_DATABASE_NAME,
        "-C",
        "-b",
        "-r1",
        "-l",
        "15",
        "-t",
        "30",
        "-h",
        "-1",
        "-w",
        "65535",
    )
    _PASSWORD_WRAPPER = (
        'test -n "${MSSQL_SA_PASSWORD:-}" && '
        'test "${#MSSQL_SA_PASSWORD}" -ge 32 || exit 97; '
        'export SQLCMDPASSWORD="$MSSQL_SA_PASSWORD"; exec "$@"'
    )
    BASE_DOCKER_ENVIRONMENT_NAMES = ("PATH", "SYSTEMROOT", "USERPROFILE")
    SQL_SERVER_ENVIRONMENT_NAMES = ("ACCEPT_EULA", "MSSQL_PID", "MSSQL_SA_PASSWORD")
    CONTAINER_START_TIMEOUT_SECONDS = 120
    CONTROL_TIMEOUT_SECONDS = 30
    SNAPSHOT_TIMEOUT_SECONDS = 45
    READINESS_LOGICAL_OPERATION = "container-readiness-poll"
    READINESS_QUERY_PURPOSE = "CONTAINER_READINESS_POLL"

    @classmethod
    def sqlcmd_options(cls, database: str = FUTURE_DATABASE_NAME) -> tuple[str, ...]:
        """Derive every fixed sqlcmd option set from one shared definition."""

        _require(
            database in {"master", FUTURE_DATABASE_NAME},
            "sqlcmd database is outside the fixed database boundary",
        )
        if database == FUTURE_DATABASE_NAME:
            return cls.SQLCMD_SNAPSHOT_OPTIONS
        options = list(cls.SQLCMD_SNAPSHOT_OPTIONS)
        options[options.index("-d") + 1] = database
        return tuple(options)
    READINESS_SCRIPT = (
        "test -f /var/opt/mssql/log/errorlog && "
        "grep -Fq 'SQL Server is now ready for client connections' "
        "/var/opt/mssql/log/errorlog"
    )
    READINESS_MAX_ATTEMPTS = 60
    READINESS_INTERVAL_SECONDS = 2.0

    @classmethod
    def _fixed_environment_names(
        cls,
        environment_names: Sequence[str] | None,
        *,
        require_sql_server_values: bool,
    ) -> tuple[str, ...]:
        default = (
            (*cls.BASE_DOCKER_ENVIRONMENT_NAMES, *cls.SQL_SERVER_ENVIRONMENT_NAMES)
            if require_sql_server_values
            else cls.BASE_DOCKER_ENVIRONMENT_NAMES
        )
        names = tuple(default if environment_names is None else environment_names)
        name_set = set(names)
        allowed_host = set(FUTURE_DOCKER_HOST_ENV_ALLOWLIST)
        sql_names = set(cls.SQL_SERVER_ENVIRONMENT_NAMES)
        _require(len(names) == len(name_set), "Future Docker environment names contain duplicates")
        _require(set(cls.BASE_DOCKER_ENVIRONMENT_NAMES) <= name_set, "Future Docker environment omits a required host name")
        _require(name_set <= allowed_host | sql_names, "Future Docker environment contains a non-allowlisted name")
        if require_sql_server_values:
            _require(sql_names <= name_set, "Container start environment omits a required SQL Server name")
        else:
            _require(not (sql_names & name_set), "Docker control environment unexpectedly contains SQL Server values")
        return tuple(sorted(name_set))

    @staticmethod
    def docker_prefix() -> tuple[str, ...]:
        return ("docker", "--context", FUTURE_DOCKER_CONTEXT)

    @staticmethod
    def readiness_argv() -> tuple[str, ...]:
        return (
            *FutureCommandFactory.docker_prefix(),
            "exec",
            FUTURE_CONTAINER_NAME,
            "bash",
            "-c",
            FutureCommandFactory.READINESS_SCRIPT,
        )

    @staticmethod
    def docker_run_argv() -> tuple[str, ...]:
        return (
            *FutureCommandFactory.docker_prefix(),
            "run",
            "--detach",
            "--pull",
            "never",
            "--name",
            FUTURE_CONTAINER_NAME,
            "--hostname",
            "prodguard-r4-sql",
            "--label",
            "com.prodguard.phase=R4",
            "--network",
            "none",
            "--restart",
            "no",
            "--env",
            "ACCEPT_EULA",
            "--env",
            "MSSQL_PID",
            "--env",
            "MSSQL_SA_PASSWORD",
            FUTURE_SQL_SERVER_IMAGE,
        )

    @staticmethod
    def sqlcmd_help_argv() -> tuple[str, ...]:
        return (
            *FutureCommandFactory.docker_prefix(),
            "exec",
            FUTURE_CONTAINER_NAME,
            FUTURE_SQLCMD_PATH,
            "-?",
        )

    @staticmethod
    def prepare_query_directory_argv() -> tuple[str, ...]:
        return (
            *FutureCommandFactory.docker_prefix(),
            "exec",
            FUTURE_CONTAINER_NAME,
            "mkdir",
            "-p",
            f"{FUTURE_CONTAINER_ROOT}/queries",
        )

    @staticmethod
    def container_snapshot_query_path(table_name: str) -> str:
        return f"{FUTURE_CONTAINER_ROOT}/queries/{snapshot_query_filename(table_name)}"

    @classmethod
    def docker_cp_snapshot_argv(cls, evidence_root: Path, table_name: str) -> tuple[str, ...]:
        expected_query = generate_snapshot_query(table_name).encode("utf-8")
        root = _reject_existing_link_components(evidence_root, error_type=EvidencePersistenceError)
        source = root / "snapshot_queries" / snapshot_query_filename(table_name)
        _reject_existing_link_components(source, error_type=EvidencePersistenceError)
        _require(source.is_file(), "Fixed staged snapshot query is missing")
        _require(source.read_bytes() == expected_query, "Fixed staged snapshot query bytes drifted")
        return (
            *cls.docker_prefix(),
            "cp",
            str(source),
            f"{FUTURE_CONTAINER_NAME}:{cls.container_snapshot_query_path(table_name)}",
        )

    @classmethod
    def sqlcmd_snapshot_argv(cls, table_name: str) -> tuple[str, ...]:
        container_query = cls.container_snapshot_query_path(table_name)
        return (
            *cls.docker_prefix(),
            "exec",
            FUTURE_CONTAINER_NAME,
            "bash",
            "-c",
            cls._PASSWORD_WRAPPER,
            "prodguard-sqlcmd",
            FUTURE_SQLCMD_PATH,
            *cls.sqlcmd_options(),
            "-i",
            container_query,
        )

    @classmethod
    def sqlcmd_submitted_script_argv(cls, case_id: str) -> tuple[str, ...]:
        _require(case_id in PENDING_CASE_IDS, "Submitted-script case is outside the fixed pending set")
        return (
            *cls.docker_prefix(),
            "exec",
            FUTURE_CONTAINER_NAME,
            "bash",
            "-c",
            cls._PASSWORD_WRAPPER,
            "prodguard-sqlcmd",
            FUTURE_SQLCMD_PATH,
            *cls.sqlcmd_options(),
            "-i",
            f"{FUTURE_CONTAINER_ROOT}/cases/{case_id}/submitted.sql",
        )

    @classmethod
    def container_start_spec(
        cls,
        environment_names: Sequence[str] | None = None,
    ) -> CommandSpec:
        return CommandSpec(
            logical_operation="container-start",
            argv=cls.docker_run_argv(),
            executable_identity="docker",
            query=QueryIdentity(purpose="CONTAINER_START"),
            expected_output_type="TEXT",
            timeout_seconds=cls.CONTAINER_START_TIMEOUT_SECONDS,
            environment_names=cls._fixed_environment_names(
                environment_names,
                require_sql_server_values=True,
            ),
            working_directory=REDACTED_REPO_ROOT,
        )

    @classmethod
    def sqlcmd_identity_spec(
        cls,
        environment_names: Sequence[str] | None = None,
    ) -> CommandSpec:
        return CommandSpec(
            logical_operation="sqlcmd-identity",
            argv=cls.sqlcmd_help_argv(),
            executable_identity="docker",
            query=QueryIdentity(purpose="SQLCMD_IDENTITY"),
            expected_output_type="SQLCMD_HELP",
            timeout_seconds=cls.CONTROL_TIMEOUT_SECONDS,
            environment_names=cls._fixed_environment_names(
                environment_names,
                require_sql_server_values=False,
            ),
            working_directory=REDACTED_REPO_ROOT,
        )

    @classmethod
    def prepare_query_directory_spec(
        cls,
        environment_names: Sequence[str] | None = None,
    ) -> CommandSpec:
        return CommandSpec(
            logical_operation="prepare-query-directory",
            argv=cls.prepare_query_directory_argv(),
            executable_identity="docker",
            query=QueryIdentity(purpose="PREPARE_QUERY_DIRECTORY"),
            expected_output_type="TEXT",
            timeout_seconds=cls.CONTROL_TIMEOUT_SECONDS,
            environment_names=cls._fixed_environment_names(
                environment_names,
                require_sql_server_values=False,
            ),
            working_directory=REDACTED_REPO_ROOT,
        )

    @classmethod
    def docker_cp_snapshot_spec(
        cls,
        evidence_root: Path,
        case_id: str,
        table_name: str,
        environment_names: Sequence[str] | None = None,
    ) -> CommandSpec:
        _require(
            case_id in CASE_SNAPSHOT_TABLES and table_name in CASE_SNAPSHOT_TABLES[case_id],
            "Snapshot copy case/table pair is outside the fixed corpus mapping",
            CorpusBoundaryError,
        )
        query_text = generate_snapshot_query(table_name)
        query_material = query_text.encode("utf-8")
        return CommandSpec(
            logical_operation="stage-snapshot-query",
            argv=cls.docker_cp_snapshot_argv(evidence_root, table_name),
            executable_identity="docker",
            query=QueryIdentity(
                purpose=f"STAGE_SNAPSHOT_{table_name}",
                source_kind="GENERATED_FILE",
                sha256=sha256_bytes(query_material),
                text=query_text,
                path=f"snapshot_queries/{snapshot_query_filename(table_name)}",
            ),
            expected_output_type="NONE",
            timeout_seconds=cls.CONTROL_TIMEOUT_SECONDS,
            case_id=case_id,
            snapshot_table=table_name,
            environment_names=cls._fixed_environment_names(
                environment_names,
                require_sql_server_values=False,
            ),
            working_directory=REDACTED_REPO_ROOT,
            query_material=query_material,
        )

    @classmethod
    def snapshot_command_spec(
        cls,
        case_id: str,
        table_name: str,
        environment_names: Sequence[str] | None = None,
    ) -> CommandSpec:
        """Build the sole SQL snapshot spec, binding evidence to executed -i."""

        _require(
            case_id in CASE_SNAPSHOT_TABLES and table_name in CASE_SNAPSHOT_TABLES[case_id],
            "Snapshot case/table pair is outside the fixed corpus mapping",
            CorpusBoundaryError,
        )
        query_text = generate_snapshot_query(table_name)
        query_material = query_text.encode("utf-8")
        return CommandSpec(
            logical_operation="snapshot-state",
            argv=cls.sqlcmd_snapshot_argv(table_name),
            executable_identity="docker",
            query=QueryIdentity(
                purpose=f"SNAPSHOT_{table_name}",
                source_kind="GENERATED_FILE",
                sha256=sha256_bytes(query_material),
                text=query_text,
                path="query.sql",
            ),
            expected_output_type=SNAPSHOT_OUTPUT_TYPE,
            timeout_seconds=cls.SNAPSHOT_TIMEOUT_SECONDS,
            case_id=case_id,
            snapshot_table=table_name,
            environment_names=cls._fixed_environment_names(
                environment_names,
                require_sql_server_values=False,
            ),
            working_directory=REDACTED_REPO_ROOT,
            query_material=query_material,
        )

    @classmethod
    def command_matches_spec(cls, spec: CommandSpec) -> bool:
        """Allow only internally fixed Docker command shapes in a CommandSpec."""

        argv = tuple(spec.argv)
        if argv[:3] != cls.docker_prefix():
            return False
        if spec.working_directory != REDACTED_REPO_ROOT:
            return False
        if spec.logical_operation == "container-start":
            return (
                argv == cls.docker_run_argv()
                and spec.expected_output_type == "TEXT"
                and spec.timeout_seconds == cls.CONTAINER_START_TIMEOUT_SECONDS
                and spec.case_id is None
                and spec.snapshot_table is None
                and spec.query.source_kind == "NONE"
                and spec.query.purpose == "CONTAINER_START"
                and spec.environment_names
                == cls._fixed_environment_names(
                    spec.environment_names,
                    require_sql_server_values=True,
                )
            )
        if spec.logical_operation == "sqlcmd-identity":
            return (
                argv == cls.sqlcmd_help_argv()
                and spec.expected_output_type == "SQLCMD_HELP"
                and spec.timeout_seconds == cls.CONTROL_TIMEOUT_SECONDS
                and spec.case_id is None
                and spec.snapshot_table is None
                and spec.query.source_kind == "NONE"
                and spec.query.purpose == "SQLCMD_IDENTITY"
                and spec.environment_names
                == cls._fixed_environment_names(
                    spec.environment_names,
                    require_sql_server_values=False,
                )
            )
        if spec.logical_operation == "prepare-query-directory":
            return (
                argv == cls.prepare_query_directory_argv()
                and spec.expected_output_type == "TEXT"
                and spec.timeout_seconds == cls.CONTROL_TIMEOUT_SECONDS
                and spec.case_id is None
                and spec.snapshot_table is None
                and spec.query.source_kind == "NONE"
                and spec.query.purpose == "PREPARE_QUERY_DIRECTORY"
                and spec.environment_names
                == cls._fixed_environment_names(
                    spec.environment_names,
                    require_sql_server_values=False,
                )
            )
        if spec.logical_operation == "stage-snapshot-query":
            if (
                spec.expected_output_type != "NONE"
                or spec.timeout_seconds != cls.CONTROL_TIMEOUT_SECONDS
                or spec.case_id not in PENDING_CASE_IDS
                or spec.snapshot_table not in CASE_SNAPSHOT_TABLES[str(spec.case_id)]
                or spec.query.source_kind != "GENERATED_FILE"
                or spec.environment_names
                != cls._fixed_environment_names(
                    spec.environment_names,
                    require_sql_server_values=False,
                )
                or len(argv) != 6
            ):
                return False
            source = Path(argv[4])
            if source.name != snapshot_query_filename(str(spec.snapshot_table)) or source.parent.name != "snapshot_queries":
                return False
            try:
                expected_argv = cls.docker_cp_snapshot_argv(
                    source.parent.parent,
                    str(spec.snapshot_table),
                )
            except RuntimeHarnessError:
                return False
            return argv == expected_argv
        if spec.logical_operation == "snapshot-state":
            return (
                spec.expected_output_type == SNAPSHOT_OUTPUT_TYPE
                and spec.timeout_seconds == cls.SNAPSHOT_TIMEOUT_SECONDS
                and spec.case_id in PENDING_CASE_IDS
                and spec.snapshot_table in CASE_SNAPSHOT_TABLES[str(spec.case_id)]
                and argv == cls.sqlcmd_snapshot_argv(str(spec.snapshot_table))
                and spec.environment_names
                == cls._fixed_environment_names(
                    spec.environment_names,
                    require_sql_server_values=False,
                )
            )
        return False


def offline_self_check() -> None:
    """Exercise pure fixed-corpus/query/parser invariants without a subprocess."""

    _require(OFFLINE_ONLY is True, "Offline runtime guard is not active")
    cases = FixedCorpusCatalog.load_fixed()
    _require(tuple(case.case_id for case in cases) == PENDING_CASE_IDS, "Fixed pending-case self-check failed")
    for table_name in TABLE_CATALOG:
        query = generate_snapshot_query(table_name)
        _require("SELECT *" not in query.upper(), "Snapshot generator emitted SELECT *")
        _require(query.count(SNAPSHOT_BEGIN) == 1 and query.count(SNAPSHOT_END) == 1, "Snapshot generator sentinel count failed")
        _require(
            f"[ProtocolRow] varchar({SNAPSHOT_HEX_CHUNK_CHARACTERS}) NOT NULL" in query
            and f"CONVERT(varchar({SNAPSHOT_HEX_CHUNK_CHARACTERS}), SUBSTRING(@payload_hex" in query
            and "SELECT [ProtocolRow]\nFROM @snapshot_rows\nORDER BY [ChunkOrdinal];" in query,
            "Snapshot generator did not emit bounded, ordinal-ordered hexadecimal rows",
        )
        empty_payload = b"[\x00]\x00".hex().upper()
        parsed = parse_snapshot_output(
            f"{SNAPSHOT_BEGIN}{empty_payload}{SNAPSHOT_END}",
            expected_table=table_name,
        )
        _require(parsed.status == "PASS" and parsed.details["row_count"] == 0, "Snapshot parser self-check failed")

    self_check_command_id = "cmd-000001-00000000000000000000000000000000"
    for case_id, table_names in CASE_SNAPSHOT_TABLES.items():
        for table_name in table_names:
            query_sha256 = sha256_bytes(generate_snapshot_query(table_name).encode("utf-8"))
            state = build_snapshot_state_record(
                case_id=case_id,
                capture_phase="PRE_STATE",
                table_name=table_name,
                rows=(),
                query_sha256=query_sha256,
                command_id=self_check_command_id,
                source_stdout_path=f"commands/{self_check_command_id}/stdout.txt",
            )
            _require(state["canonical_json_sha256"] == sha256_bytes(b"[]"), "Snapshot state self-check failed")

    fake_help = (
        b"Microsoft (R) SQL Server Command Line Tool\n"
        b"Version 18.0\n"
        b"-S -U -d -C -b -r[0|1] -l -t -h -w -y -i\n"
    )
    identity = build_sqlcmd_identity_record(
        probe_output=fake_help,
        probe_command_id=self_check_command_id,
        probe_output_path=f"commands/{self_check_command_id}/stdout.txt",
    )
    _require(identity["variant"] == "ODBC", "sqlcmd variant self-check failed")
    _require(all(identity["supported_options"].values()), "sqlcmd option self-check failed")

    _require(
        0 < SNAPSHOT_HEX_CHUNK_CHARACTERS < 65535
        and SNAPSHOT_HEX_CHUNK_CHARACTERS % 2 == 0,
        "Snapshot HEX chunk width must be bounded below -w 65535 and byte-aligned",
    )
    options = FutureCommandFactory.SQLCMD_SNAPSHOT_OPTIONS
    _require("-P" not in options and "-W" not in options and "-Y" not in options, "Unsafe or incompatible sqlcmd option is present")
    _require(
        options.count("-h") == 1
        and options[options.index("-h") + 1] == "-1"
        and "-y" not in options,
        "Observed sqlcmd mutual-exclusion rule for -h and -y 0 is violated",
    )
    _require(FUTURE_SQL_IDENTITY == "sa", "Future corpus identity drifted from the approved SA-only design")


def main() -> int:
    if len(sys.argv) != 1:
        print("RUNTIME_HARNESS: BLOCKED")
        print("SANITIZED_FAILURE: validate_runtime.py accepts no arguments")
        return 2
    print("RUNTIME_HARNESS_MODE: R4C_OFFLINE_ONLY")
    print("LIVE_SQL_EXECUTION: REFUSED_REQUIRES_SEPARATE_HUMAN_AUTHORIZATION")
    print("FUTURE_SQL_IDENTITY: SA_DISPOSABLE_SYNTHETIC_CONTAINER_ONLY_NOT_PRODUCTION_GUIDANCE")
    try:
        offline_self_check()
    except Exception as exc:
        print("RUNTIME_HARNESS_SELF_CHECK: BLOCKED")
        print(f"SANITIZED_FAILURE_CATEGORY: {type(exc).__name__}")
        return 1
    print("RUNTIME_HARNESS_SELF_CHECK: PASS")
    print("PENDING_FIXED_CASES: 9")
    print("DOCKER_SQL_SQLCMD_API_EXECUTION: NOT_INVOKED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
