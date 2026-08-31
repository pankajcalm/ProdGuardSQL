#!/usr/bin/env python3
"""Authorization-gated orchestration for future fixed-corpus live validation.

This module contains the high-level fail-closed sequence and its fixed-scope
Docker/SQL Server adapter.  Nothing is invoked at import time, and the adapter
cannot be constructed by the CLI until the exact R4D checkpoint is present.

Importing this module has no side effects.  In particular, it does not inspect
the authorization environment, create an adapter, or launch a process.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import re
import secrets
import stat
import subprocess
import sys
import threading
import time
from typing import Any, BinaryIO, Callable, Mapping, Protocol, Sequence
import uuid

from validate_runtime import (
    AUTHENTICATION_SMOKE_EXPECTED,
    AtomicJsonStore,
    CASE_SNAPSHOT_TABLES,
    EXPECTED_SQL_ERRORS,
    EvidencePersistenceError,
    FIXED_CORPUS_COMMIT,
    FIXED_CORPUS_NORMALIZED_SHA256,
    FUTURE_CONTAINER_NAME,
    FUTURE_CONTAINER_ROOT,
    FUTURE_DATABASE_NAME,
    FUTURE_DOCKER_CONTEXT,
    FUTURE_SQLCMD_PATH,
    FUTURE_SQL_IDENTITY,
    FUTURE_SQL_SERVER_IMAGE,
    FUTURE_SQL_SERVER_IMAGE_DIGEST,
    LIVE_SQL_CREDENTIAL_MINIMUM_LENGTH,
    PENDING_CASE_IDS,
    REDACTED_REPO_ROOT,
    REPO_ROOT,
    SNAPSHOT_OUTPUT_TYPE,
    SQLCMD_RELEVANT_OPTIONS,
    TABLE_CATALOG,
    FixedCorpusCase,
    FixedCorpusCatalog,
    FutureCommandFactory,
    ParserResult,
    SecretRedactor,
    SnapshotParseError,
    build_future_docker_child_environment,
    build_expected_sql_error_comparison,
    build_snapshot_state_record,
    build_sqlcmd_identity_record,
    canonical_sha256,
    generate_snapshot_query,
    parse_authentication_smoke_output,
    parse_scalar_output,
    parse_snapshot_output,
    read_strict_json,
    require_sqlcmd_identity_ready,
    sha256_bytes,
    sha256_file,
    snapshot_query_filename,
    utc_now,
    validate_case_runtime_evidence_bundle,
    validate_readiness_evidence_bundle,
    validate_runtime_record,
)


AUTHORIZATION_VARIABLE = "PRODGUARD_CORPUS_EXECUTION_APPROVED"
AUTHORIZATION_TOKEN = "R4D"

AUTHORIZATION_STATUSES = frozenset(
    {"ABSENT", "PRESENT_INCORRECT", "PRESENT_MATCHED"}
)
CASE_RUNTIME_CLASSIFICATIONS = frozenset(
    {"MATCHED", "MISMATCHED", "BLOCKED_BY_INFRASTRUCTURE"}
)
SAFE_FAILURE_CLASSIFICATIONS = frozenset(
    {
        "AUTHORIZATION_REQUIRED",
        "CORPUS_INTEGRITY_FAILURE",
        "INFRASTRUCTURE_FAILURE",
        "READINESS_TIMEOUT",
        "ISOLATION_FAILURE",
        "SQLCMD_IDENTITY_FAILURE",
        "AUTHENTICATION_FAILURE",
        "DATABASE_RESET_FAILURE",
        "PRECONDITION_MISMATCH",
        "EVIDENCE_INCOMPLETE",
        "QUERY_HASH_MISMATCH",
        "CASE_RUNTIME_BLOCKED",
        "CLEANUP_FAILURE",
        "RESIDUE_DETECTED",
        "UNEXPECTED_FAILURE",
    }
)

GLOBAL_SUCCESS_SEQUENCE = (
    "01_verify_repository_and_corpus_hashes",
    "02_verify_docker_context",
    "03_verify_pinned_image_digest",
    "04_verify_no_conflicting_container",
    "05_start_one_isolated_container",
    "06_wait_for_readiness",
    "07_record_isolation_metadata",
    "08_prove_sqlcmd_identity_version_help",
    "09_require_sqlcmd_identity_ready",
    "10_authenticate",
    "11_recreate_fixed_synthetic_database",
    "12_execute_exact_pending_cases",
    "13_validate_all_runtime_evidence",
    "14_update_permitted_execution_validation_metadata",
    "15_cleanup_in_finally",
    "16_verify_zero_residue",
)

CASE_SUCCESS_SEQUENCE = (
    "a_recreate_reset_isolated_case_state",
    "b_install_shared_schema",
    "c_install_committed_seed",
    "d_run_every_precondition",
    "e_require_preconditions_matched",
    "f_capture_pre_state",
    "g_validate_retained_evidence_and_query_hash",
    "h_execute_first_run_exactly_as_committed",
    "i_capture_first_post_state",
    "j_run_first_postconditions",
    "k_produce_first_state_diff",
    "l_execute_identical_second_run",
    "m_capture_second_state_postconditions_and_diff",
    "n_calculate_idempotency",
    "o_create_runtime_validation_record",
    "p_require_runtime_evidence_not_corrupt",
    "q_drop_recreate_before_next_case",
)


@dataclass(frozen=True)
class FixedLiveConfiguration:
    """The sole live configuration; callers cannot override any field."""

    corpus_commit: str = field(default=FIXED_CORPUS_COMMIT, init=False)
    corpus_digest: str = field(
        default=FIXED_CORPUS_NORMALIZED_SHA256, init=False
    )
    docker_context: str = field(default=FUTURE_DOCKER_CONTEXT, init=False)
    image_reference: str = field(default=FUTURE_SQL_SERVER_IMAGE, init=False)
    image_digest: str = field(default=FUTURE_SQL_SERVER_IMAGE_DIGEST, init=False)
    container_name: str = field(default=FUTURE_CONTAINER_NAME, init=False)
    database_name: str = field(default=FUTURE_DATABASE_NAME, init=False)
    sqlcmd_path: str = field(default=FUTURE_SQLCMD_PATH, init=False)
    sql_identity: str = field(default=FUTURE_SQL_IDENTITY, init=False)
    pending_case_ids: tuple[str, ...] = field(
        default=PENDING_CASE_IDS, init=False
    )
    container_network: str = field(default="none", init=False)
    published_ports: tuple[str, ...] = field(default=(), init=False)
    mounted_volumes: tuple[str, ...] = field(default=(), init=False)


FIXED_LIVE_CONFIGURATION = FixedLiveConfiguration()


@dataclass(frozen=True)
class AuthorizationRecord:
    variable_name: str
    status: str
    is_security_credential: bool = False
    identity_verified: bool = False

    def __post_init__(self) -> None:
        if self.variable_name != AUTHORIZATION_VARIABLE:
            raise ValueError("authorization record has an unexpected variable")
        if self.status not in AUTHORIZATION_STATUSES:
            raise ValueError("authorization record has an invalid status")
        if self.is_security_credential or self.identity_verified:
            raise ValueError("the R4D checkpoint cannot claim security identity")

    def as_dict(self) -> dict[str, object]:
        return {
            "variable_name": self.variable_name,
            "status": self.status,
            "is_security_credential": self.is_security_credential,
            "identity_verified": self.identity_verified,
        }


@dataclass(frozen=True)
class CaseOutcome:
    case_id: str
    runtime_classification: str

    def __post_init__(self) -> None:
        if self.case_id not in PENDING_CASE_IDS:
            raise ValueError("case outcome is outside the fixed pending set")
        if self.runtime_classification not in CASE_RUNTIME_CLASSIFICATIONS:
            raise ValueError("case outcome has an invalid classification")


@dataclass(frozen=True)
class SafeFailureDiagnostic:
    """Narrow, credential-free diagnostic retained for outer exceptions."""

    originating_gate: str
    exception_type: str
    sanitized_message: str
    record_type: str = field(default="OUTER_FAILURE_DIAGNOSTIC", init=False)
    credential_redaction_applied: bool = field(default=True, init=False)
    sensitive_values_retained: bool = field(default=False, init=False)

    def __post_init__(self) -> None:
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,200}", self.originating_gate):
            raise ValueError("failure diagnostic has an invalid originating gate")
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]{0,199}", self.exception_type):
            raise ValueError("failure diagnostic has an invalid exception type")
        if not self.sanitized_message.strip():
            raise ValueError("failure diagnostic has an empty sanitized message")
        if SecretRedactor().contains_prohibited_credential_text(
            self.sanitized_message
        ):
            raise ValueError("failure diagnostic retains credential-shaped text")

    def as_dict(self) -> dict[str, object]:
        return {
            "record_type": self.record_type,
            "originating_gate": self.originating_gate,
            "exception_type": self.exception_type,
            "sanitized_message": self.sanitized_message,
            "credential_redaction_applied": self.credential_redaction_applied,
            "sensitive_values_retained": self.sensitive_values_retained,
        }


@dataclass(frozen=True)
class LiveRunReport:
    authorization: AuthorizationRecord
    status: str
    failure_classification: str | None
    blocked_step: str | None
    steps: tuple[str, ...]
    cases: tuple[CaseOutcome, ...]
    cleanup_status: str
    residue_status: str
    adapter_constructed: bool
    failure_diagnostic: SafeFailureDiagnostic | None = None

    def as_dict(self) -> dict[str, object]:
        """Return a deliberately narrow, credential-free report."""

        return {
            "authorization": self.authorization.as_dict(),
            "status": self.status,
            "failure_classification": self.failure_classification,
            "blocked_step": self.blocked_step,
            "steps": list(self.steps),
            "cases": [
                {
                    "case_id": outcome.case_id,
                    "runtime_classification": outcome.runtime_classification,
                }
                for outcome in self.cases
            ],
            "cleanup_status": self.cleanup_status,
            "residue_status": self.residue_status,
            "adapter_constructed": self.adapter_constructed,
            "failure_diagnostic": (
                self.failure_diagnostic.as_dict()
                if self.failure_diagnostic is not None
                else None
            ),
        }


class AdapterOperationError(RuntimeError):
    """A safe adapter failure containing no raw command or provider output."""

    def __init__(self, operation: str, classification: str) -> None:
        safe_classification = (
            classification
            if classification in SAFE_FAILURE_CLASSIFICATIONS
            else "UNEXPECTED_FAILURE"
        )
        super().__init__(operation)
        self.operation = operation
        self.classification = safe_classification


class LiveOrchestrationBlocked(RuntimeError):
    """Fail-closed control signal with only safe classifications."""

    def __init__(
        self,
        step: str,
        classification: str,
        cause_type: str | None = None,
    ) -> None:
        safe_classification = (
            classification
            if classification in SAFE_FAILURE_CLASSIFICATIONS
            else "UNEXPECTED_FAILURE"
        )
        super().__init__(step)
        self.step = step
        self.classification = safe_classification
        self.cause_type = cause_type


class LiveRuntimeAdapter(Protocol):
    """Semantic boundary: no method accepts paths, argv, or connection data."""

    def verify_repository_and_corpus_hashes(self) -> bool: ...

    def verify_docker_context(self) -> bool: ...

    def verify_pinned_image_digest(self) -> bool: ...

    def verify_no_conflicting_container(self) -> bool: ...

    def start_one_isolated_container(self) -> bool: ...

    def wait_for_readiness(self) -> bool: ...

    def record_isolation_metadata(self) -> bool: ...

    def verify_sqlcmd_executable(self) -> bool: ...

    def capture_sqlcmd_identity(self) -> Mapping[str, Any]: ...

    def authenticate(self) -> bool: ...

    def recreate_fixed_synthetic_database(self) -> bool: ...

    def recreate_reset_case_state(self, case_id: str) -> bool: ...

    def install_shared_schema(self, case_id: str) -> bool: ...

    def install_committed_seed(self, case_id: str) -> bool: ...

    def run_every_precondition(self, case_id: str) -> bool: ...

    def capture_pre_state(self, case_id: str) -> bool: ...

    def validate_retained_preexecution_evidence(self, case_id: str) -> bool: ...

    def verify_submitted_query_hash(self, case_id: str) -> bool: ...

    def execute_submitted_script(self, case_id: str, run_number: int) -> bool: ...

    def capture_first_post_state(self, case_id: str) -> bool: ...

    def run_first_postconditions(self, case_id: str) -> bool: ...

    def produce_first_state_diff(self, case_id: str) -> bool: ...

    def capture_second_state(self, case_id: str) -> bool: ...

    def run_second_postconditions(self, case_id: str) -> bool: ...

    def produce_second_state_diff(self, case_id: str) -> bool: ...

    def calculate_idempotency(self, case_id: str) -> bool: ...

    def create_case_runtime_validation_record(
        self, case_id: str
    ) -> Mapping[str, Any]: ...

    def validate_case_runtime_record(
        self, case_id: str, record: Mapping[str, Any]
    ) -> bool: ...

    def drop_recreate_before_next_case(self, case_id: str) -> bool: ...

    def validate_all_runtime_evidence(
        self, records: Sequence[Mapping[str, Any]]
    ) -> bool: ...

    def update_permitted_execution_validation_metadata(
        self, records: Sequence[Mapping[str, Any]]
    ) -> bool: ...

    def cleanup_owned_container(self) -> bool: ...

    def verify_zero_residue(self) -> bool: ...

    def sanitize_failure_message(self, message: str) -> str: ...


@dataclass(frozen=True)
class FixedProcessOutcome:
    command_id: str
    command_record_path: str
    result_record_path: str
    stdout_path: Path
    stderr_path: Path
    result: Mapping[str, Any]
    parser_result: ParserResult | None


def _query_none(purpose: str) -> dict[str, object]:
    return {
        "applicability": "NOT_APPLICABLE",
        "purpose": purpose,
        "source_kind": "NONE",
        "query_text": None,
        "query_file_path": None,
        "query_sha256": None,
    }


_DIAGNOSTIC_SANITIZATION_FAILED = (
    "Exception detail omitted because safe sanitization failed."
)
_DIAGNOSTIC_MESSAGE_EMPTY = "Exception provided no message."


def _exception_type_name(exc: BaseException) -> str:
    try:
        name = type(exc).__name__
    except Exception:
        return "UnexpectedException"
    return (
        name
        if isinstance(name, str)
        and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]{0,199}", name)
        else "UnexpectedException"
    )


def _exception_message(exc: BaseException) -> str:
    try:
        return str(exc)
    except Exception:
        return _DIAGNOSTIC_SANITIZATION_FAILED


def _sanitize_failure_message(
    message: str,
    sanitizer: Callable[[str], str] | None = None,
) -> str:
    """Return bounded diagnostic text with fixed and exact-value redaction."""

    generic = SecretRedactor()
    try:
        candidate = sanitizer(message) if sanitizer is not None else message
        if not isinstance(candidate, str):
            raise TypeError("diagnostic sanitizer returned a non-string")
        candidate = generic.redact_text(candidate).strip()
    except Exception:
        return _DIAGNOSTIC_SANITIZATION_FAILED
    if not candidate:
        return _DIAGNOSTIC_MESSAGE_EMPTY
    if generic.contains_prohibited_credential_text(candidate):
        return _DIAGNOSTIC_SANITIZATION_FAILED
    return candidate[:2000]


def _failure_diagnostic(
    gate: str,
    exception_type: str,
    message: str,
    *,
    sanitizer: Callable[[str], str] | None = None,
) -> SafeFailureDiagnostic:
    normalized_gate = (
        gate
        if isinstance(gate, str)
        and re.fullmatch(r"[A-Za-z0-9_.-]{1,200}", gate)
        else "unclassified_orchestration_failure"
    )
    normalized_type = (
        exception_type
        if isinstance(exception_type, str)
        and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]{0,199}", exception_type)
        else "UnexpectedException"
    )
    return SafeFailureDiagnostic(
        originating_gate=normalized_gate,
        exception_type=normalized_type,
        sanitized_message=_sanitize_failure_message(message, sanitizer),
    )


def _adapter_failure_diagnostic(
    gate: str,
    exc: BaseException,
    adapter: object,
) -> SafeFailureDiagnostic:
    """Sanitize an adapter-era exception with its exact-value redactor."""

    try:
        sanitizer = getattr(adapter, "sanitize_failure_message")
    except Exception:
        return _failure_diagnostic(
            gate,
            _exception_type_name(exc),
            _DIAGNOSTIC_SANITIZATION_FAILED,
        )
    if not callable(sanitizer):
        return _failure_diagnostic(
            gate,
            _exception_type_name(exc),
            _DIAGNOSTIC_SANITIZATION_FAILED,
        )
    return _failure_diagnostic(
        gate,
        _exception_type_name(exc),
        _exception_message(exc),
        sanitizer=sanitizer,
    )


def _blocked_failure_diagnostic(
    exc: LiveOrchestrationBlocked,
    adapter: object,
) -> SafeFailureDiagnostic | None:
    cause = exc.__cause__
    if cause is None:
        if exc.cause_type is None:
            return None
        return _failure_diagnostic(
            exc.step,
            exc.cause_type,
            _DIAGNOSTIC_SANITIZATION_FAILED,
        )
    return _adapter_failure_diagnostic(exc.step, cause, adapter)


def _repository_relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(REPO_ROOT.resolve()).as_posix()
    except ValueError as exc:
        raise AdapterOperationError(
            "repository_path_boundary", "CORPUS_INTEGRITY_FAILURE"
        ) from exc


def _query_committed(
    path: Path,
    purpose: str,
    *,
    verified_sha256: str | None = None,
) -> dict[str, object]:
    relative = _repository_relative(path)
    if verified_sha256 is not None and not re.fullmatch(
        r"[a-f0-9]{64}", verified_sha256
    ):
        raise AdapterOperationError(
            "committed_query_identity", "CORPUS_INTEGRITY_FAILURE"
        )
    return {
        "applicability": "APPLICABLE",
        "purpose": purpose,
        "source_kind": "COMMITTED_FILE",
        "query_text": None,
        "query_file_path": relative,
        "query_sha256": (
            verified_sha256
            if verified_sha256 is not None
            else sha256_bytes(path.read_bytes())
        ),
    }


def _query_snapshot(table_name: str) -> dict[str, object]:
    query = generate_snapshot_query(table_name)
    return {
        "applicability": "APPLICABLE",
        "purpose": f"SNAPSHOT_{table_name}",
        "source_kind": "GENERATED_FILE",
        "query_text": query,
        "query_file_path": "query.sql",
        "query_sha256": sha256_bytes(query.encode("utf-8")),
    }


class FixedDockerCommandExecutor:
    """Durably capture one internally built Docker CLI command.

    This private low-level component accepts only Docker argv and a stripped
    child environment.  The semantic production adapter is the sole caller;
    no CLI or public entry point exposes argv, query text, or paths.
    """

    _REQUIRED_STDOUT_TYPES = frozenset(
        {SNAPSHOT_OUTPUT_TYPE, "SQLCMD_HELP", "SCALAR_RESULT", "AUTHENTICATION_SMOKE"}
    )

    def __init__(self, evidence_root: Path, sa_password: str) -> None:
        if len(sa_password) < LIVE_SQL_CREDENTIAL_MINIMUM_LENGTH:
            raise AdapterOperationError(
                "initialize_command_executor", "AUTHENTICATION_FAILURE"
            )
        self.evidence_root = evidence_root.resolve()
        self.commands_root = self.evidence_root / "commands"
        self.commands_root.mkdir(parents=True, exist_ok=False)
        self.store = AtomicJsonStore()
        self.redactor = SecretRedactor(
            (sa_password,),
            private_paths={str(self.evidence_root): "<EVIDENCE_ROOT>"},
        )
        self._sequence = 0

    def _new_command(self) -> tuple[str, Path]:
        self._sequence += 1
        command_id = f"cmd-{self._sequence:06d}-{uuid.uuid4().hex}"
        directory = self.commands_root / command_id
        directory.mkdir(exist_ok=False)
        return command_id, directory

    def _relative(self, path: Path) -> str:
        try:
            return path.resolve().relative_to(self.evidence_root).as_posix()
        except ValueError as exc:
            raise AdapterOperationError(
                "evidence_path_boundary", "EVIDENCE_INCOMPLETE"
            ) from exc

    @staticmethod
    def _pump_stream(
        source: BinaryIO,
        destination: BinaryIO,
        redactor: Any,
        errors: list[str],
        stream_name: str,
        lock: threading.Lock,
    ) -> None:
        try:
            while True:
                chunk = source.read(64 * 1024)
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

    @staticmethod
    def _sync_close(handle: BinaryIO) -> None:
        handle.flush()
        os.fsync(handle.fileno())
        handle.close()

    @staticmethod
    def _validate_docker_argv(argv: Sequence[str]) -> None:
        if not argv or argv[0] != "docker":
            raise AdapterOperationError(
                "docker_argv_boundary", "INFRASTRUCTURE_FAILURE"
            )
        fixed_context_prefix = ("docker", "--context", FUTURE_DOCKER_CONTEXT)
        if tuple(argv) != ("docker", "context", "show") and tuple(argv[:3]) != fixed_context_prefix:
            raise AdapterOperationError(
                "docker_context_boundary", "ISOLATION_FAILURE"
            )
        prohibited = (
            "OPENAI_API_KEY",
            "ANTHROPIC_API_KEY",
            "PRODGUARD_CORPUS_EXECUTION_APPROVED",
        )
        for item in argv:
            if (
                item == "-P"
                or item.startswith("-P")
                or item == "--password"
                or item.startswith("--password=")
                or any(name in item for name in prohibited)
            ):
                raise AdapterOperationError(
                    "docker_credential_boundary", "AUTHENTICATION_FAILURE"
                )

    def execute(
        self,
        *,
        logical_operation: str,
        argv: Sequence[str],
        process_environment: Mapping[str, str],
        expected_output_type: str = "TEXT",
        timeout_seconds: float = 30.0,
        case_id: str | None = None,
        snapshot_table: str | None = None,
        query_identity: Mapping[str, object] | None = None,
        parser: Callable[[Path, Path], ParserResult] | None = None,
    ) -> FixedProcessOutcome:
        self._validate_docker_argv(argv)
        if not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", logical_operation):
            raise AdapterOperationError(
                "logical_operation_boundary", "EVIDENCE_INCOMPLETE"
            )
        if not (0 < timeout_seconds <= 600):
            raise AdapterOperationError(
                logical_operation, "INFRASTRUCTURE_FAILURE"
            )
        if case_id is not None and case_id not in PENDING_CASE_IDS:
            raise AdapterOperationError(
                logical_operation, "CORPUS_INTEGRITY_FAILURE"
            )
        if snapshot_table is not None and (
            case_id is None or snapshot_table not in CASE_SNAPSHOT_TABLES[case_id]
        ):
            raise AdapterOperationError(
                logical_operation, "CORPUS_INTEGRITY_FAILURE"
            )
        environment = {str(name): str(value) for name, value in process_environment.items()}
        if set(environment) & {
            "OPENAI_API_KEY",
            "ANTHROPIC_API_KEY",
            AUTHORIZATION_VARIABLE,
            "DOCKER_HOST",
            "DOCKER_CONTEXT",
        }:
            raise AdapterOperationError(
                logical_operation, "AUTHENTICATION_FAILURE"
            )
        if "MSSQL_SA_PASSWORD" in environment and len(environment["MSSQL_SA_PASSWORD"]) < LIVE_SQL_CREDENTIAL_MINIMUM_LENGTH:
            raise AdapterOperationError(
                logical_operation, "AUTHENTICATION_FAILURE"
            )

        command_id, directory = self._new_command()
        command_path = directory / "command.json"
        result_path = directory / "result.json"
        stdout_path = directory / "stdout.txt"
        stderr_path = directory / "stderr.txt"
        started_at = utc_now()
        started = time.perf_counter_ns()

        sanitized_argv = [self.redactor.redact_text(str(item)) for item in argv]
        if any(self.redactor.contains_prohibited_credential_text(str(item)) for item in argv):
            raise AdapterOperationError(
                logical_operation, "AUTHENTICATION_FAILURE"
            )
        command_record = {
            "schema_version": "1.1",
            "artifact_type": "COMMAND",
            "record_state": "READY_TO_LAUNCH",
            "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
            "live_execution_authorized": True,
            "command_id": command_id,
            "logical_operation": logical_operation,
            "case_id": case_id,
            "snapshot_table": snapshot_table,
            "query_identity": dict(query_identity or _query_none(logical_operation.upper())),
            "sanitized_argv": sanitized_argv,
            "executable": {
                "identity": "DOCKER",
                "path": "docker",
                "variant": "DOCKER_CLI",
            },
            "environment_variable_names": sorted(environment),
            "working_directory": REDACTED_REPO_ROOT,
            "started_at": started_at,
            "expected_output_type": expected_output_type,
            "timeout_ms": int(timeout_seconds * 1000),
            "credential_redaction_applied": True,
            "sensitive_values_retained": False,
        }
        validate_runtime_record(command_record)
        self.store.atomic_write_json(command_path, command_record)

        process: subprocess.Popen[bytes] | None = None
        exit_code: int | None = None
        timed_out = False
        termination = "LAUNCH_FAILED"
        launch_exception: dict[str, str] | None = None
        classification = "PROCESS_LAUNCH_EXCEPTION"
        stream_errors: list[str] = []
        stream_lock = threading.Lock()
        threads: list[threading.Thread] = []
        stdout_handle: BinaryIO | None = None
        stderr_handle: BinaryIO | None = None
        try:
            try:
                stdout_handle = stdout_path.open("xb", buffering=0)
                stderr_handle = stderr_path.open("xb", buffering=0)
            except Exception as exc:
                if stdout_handle is not None:
                    stdout_handle.close()
                for path in (stdout_path, stderr_path):
                    if not path.exists():
                        self.store.atomic_write_bytes(path, b"")
                classification = "EVIDENCE_WRITE_FAILED"
                launch_exception = {
                    "exception_type": type(exc).__name__,
                    "sanitized_message": self.redactor.redact_text(str(exc))
                    or "Output evidence could not be opened before launch.",
                }
            else:
                try:
                    creationflags = (
                        subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
                    )
                    process = subprocess.Popen(
                        list(argv),
                        cwd=REPO_ROOT,
                        env=environment,
                        shell=False,
                        stdin=subprocess.DEVNULL,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        bufsize=0,
                        creationflags=creationflags,
                    )
                except Exception as exc:
                    launch_exception = {
                        "exception_type": type(exc).__name__,
                        "sanitized_message": self.redactor.redact_text(str(exc))
                        or "Docker process launch failed without an operating-system message.",
                    }

                if process is not None:
                    if process.stdout is None or process.stderr is None:
                        stream_errors.append("launcher:missing_pipe")
                    else:
                        for source, destination, stream_name in (
                            (process.stdout, stdout_handle, "stdout"),
                            (process.stderr, stderr_handle, "stderr"),
                        ):
                            thread = threading.Thread(
                                target=self._pump_stream,
                                args=(
                                    source,
                                    destination,
                                    self.redactor.stream(),
                                    stream_errors,
                                    stream_name,
                                    stream_lock,
                                ),
                                daemon=False,
                            )
                            thread.start()
                            threads.append(thread)
                    try:
                        exit_code = process.wait(timeout=timeout_seconds)
                        termination = "EXITED"
                    except subprocess.TimeoutExpired:
                        timed_out = True
                        try:
                            process.terminate()
                            exit_code = process.wait(timeout=2.0)
                            termination = "TERMINATED"
                        except Exception:
                            try:
                                process.kill()
                                exit_code = process.wait(timeout=2.0)
                                termination = "KILLED"
                            except Exception as exc:
                                termination = "UNKNOWN"
                                launch_exception = {
                                    "exception_type": type(exc).__name__,
                                    "sanitized_message": self.redactor.redact_text(
                                        str(exc)
                                    )
                                    or "Timed-out process could not be reaped.",
                                }
                    except Exception as exc:
                        classification = "PROCESS_WAIT_FAILED"
                        launch_exception = {
                            "exception_type": type(exc).__name__,
                            "sanitized_message": self.redactor.redact_text(str(exc))
                            or "Process wait failed without an operating-system message.",
                        }
                        try:
                            process.kill()
                            exit_code = process.wait(timeout=2.0)
                            termination = "KILLED"
                        except Exception:
                            termination = "UNKNOWN"

                    for thread in threads:
                        thread.join(timeout=5.0)
                    if any(thread.is_alive() for thread in threads):
                        stream_errors.append("stream:drain_timeout")
                        for source in (process.stdout, process.stderr):
                            if source is not None:
                                try:
                                    source.close()
                                except Exception:
                                    pass
                        for thread in threads:
                            thread.join(timeout=5.0)

                    if stream_errors:
                        classification = "OUTPUT_CAPTURE_FAILED"
                    elif classification == "PROCESS_WAIT_FAILED":
                        pass
                    elif timed_out:
                        classification = "PROCESS_TIMEOUT"
                    elif exit_code == 0:
                        classification = "NONE"
                    else:
                        classification = "PROCESS_EXIT_NONZERO"
        finally:
            finalize_failed = False
            for handle in (stdout_handle, stderr_handle):
                if handle is None or handle.closed:
                    continue
                try:
                    self._sync_close(handle)
                except Exception:
                    finalize_failed = True
                    try:
                        handle.close()
                    except Exception:
                        pass
            if finalize_failed:
                classification = "EVIDENCE_WRITE_FAILED"

        if (
            classification == "NONE"
            and expected_output_type in self._REQUIRED_STDOUT_TYPES
            and stdout_path.stat().st_size == 0
        ):
            classification = "OUTPUT_CAPTURE_FAILED"

        elapsed_ms = max(0, (time.perf_counter_ns() - started) // 1_000_000)
        result = {
            "schema_version": "1.1",
            "artifact_type": "RESULT",
            "record_state": "CAPTURE_COMPLETE_PARSE_PENDING",
            "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
            "live_execution_observed": process is not None,
            "command_id": command_id,
            "process_launched": process is not None,
            "exit_code": exit_code,
            "finished_at": utc_now(),
            "elapsed_ms": elapsed_ms,
            "timed_out": timed_out,
            "termination": termination,
            "stdout_path": f"commands/{command_id}/stdout.txt",
            "stderr_path": f"commands/{command_id}/stderr.txt",
            "stdout_byte_count": stdout_path.stat().st_size,
            "stderr_byte_count": stderr_path.stat().st_size,
            "stdout_sha256": sha256_file(stdout_path),
            "stderr_sha256": sha256_file(stderr_path),
            "expected_output_type": expected_output_type,
            "parser_status": "PENDING",
            "parser_result": None,
            "failure_classification": classification,
            "launch_exception": launch_exception,
            "credential_redaction_applied": True,
            "sensitive_values_retained": False,
        }
        validate_runtime_record(result)
        self.store.atomic_write_json(result_path, result)

        effective_parser = parser
        if expected_output_type == SNAPSHOT_OUTPUT_TYPE and parser is None:
            effective_parser = lambda out, err: parse_snapshot_output(
                out, err, expected_table=snapshot_table
            )
        elif expected_output_type == "SCALAR_RESULT" and parser is None:
            effective_parser = parse_scalar_output
        elif expected_output_type == "AUTHENTICATION_SMOKE" and parser is None:
            effective_parser = parse_authentication_smoke_output

        parser_result: ParserResult | None = None
        if classification == "NONE" and effective_parser is not None:
            try:
                parser_result = effective_parser(stdout_path, stderr_path)
            except SnapshotParseError as exc:
                parser_result = ParserResult(
                    status="FAIL",
                    failure_classification=exc.classification,
                    details={"sanitized_message": self.redactor.redact_text(str(exc))},
                )
            except Exception as exc:
                parser_result = ParserResult(
                    status="FAIL",
                    failure_classification="PARSER_EXCEPTION",
                    details={
                        "exception_type": type(exc).__name__,
                        "sanitized_message": self.redactor.redact_text(str(exc))
                        or "Parser failed without a message.",
                    },
                )
            if parser_result.status != "PASS":
                classification = parser_result.failure_classification

        final = dict(result)
        final.update(
            {
                "record_state": "FINAL",
                "parser_status": (
                    "SUCCESS"
                    if parser_result is not None and parser_result.status == "PASS"
                    else "FAILED"
                    if parser_result is not None
                    else "NOT_APPLICABLE"
                ),
                "parser_result": parser_result.record() if parser_result is not None else None,
                "failure_classification": classification,
            }
        )
        validate_runtime_record(final)
        self.store.atomic_write_json(result_path, final)
        return FixedProcessOutcome(
            command_id=command_id,
            command_record_path=self._relative(command_path),
            result_record_path=self._relative(result_path),
            stdout_path=stdout_path,
            stderr_path=stderr_path,
            result=final,
            parser_result=parser_result,
        )


@dataclass
class _CaseExecutionState:
    case: FixedCorpusCase
    contract: Mapping[str, Any]
    ground_truth: Mapping[str, Any]
    condition_paths: dict[str, list[str]] = field(default_factory=dict)
    condition_records: dict[str, list[Mapping[str, Any]]] = field(default_factory=dict)
    snapshot_paths: dict[str, list[str]] = field(default_factory=dict)
    snapshot_records: dict[str, list[Mapping[str, Any]]] = field(default_factory=dict)
    run_outcomes: dict[int, FixedProcessOutcome] = field(default_factory=dict)
    expected_error_observed: dict[int, bool] = field(default_factory=dict)
    diff_paths: dict[int, str] = field(default_factory=dict)
    diff_records: dict[int, Mapping[str, Any]] = field(default_factory=dict)
    row_diffs: dict[int, list[Mapping[str, Any]]] = field(default_factory=dict)
    idempotency_result: str | None = None
    isolated_probe_path: str | None = None
    isolated_probe_matched: bool = False
    runtime_record_path: str | None = None
    supporting_paths: list[str] = field(default_factory=list)
    submitted_container_path: str | None = None
    submitted_sha256: str | None = None
    submitted_binding_paths: list[str] = field(default_factory=list)
    expected_error_paths: dict[int, str] = field(default_factory=dict)
    sql_error_observations: dict[int, Mapping[str, Any] | None] = field(
        default_factory=dict
    )


class ConcreteProductionAdapter:
    """Concrete, fixed-scope Docker/SQL Server adapter for an authorized R4D run."""
    _SERVER_IDENTITY_BEGIN = "__PRODGUARD_SERVER_IDENTITY_BEGIN__"
    _SERVER_IDENTITY_END = "__PRODGUARD_SERVER_IDENTITY_END__"

    def __init__(self, configuration: FixedLiveConfiguration) -> None:
        if configuration is not FIXED_LIVE_CONFIGURATION:
            raise AdapterOperationError(
                "construct_production_adapter", "CORPUS_INTEGRITY_FAILURE"
            )
        self.configuration = configuration
        self.run_id = uuid.uuid4().hex
        self.run_label = f"com.prodguard.run={self.run_id}"
        self.evidence_root = self._new_evidence_root()
        self.store = AtomicJsonStore()
        self.store.atomic_write_json(
            self.evidence_root / "authorization.json",
            AuthorizationRecord(
                variable_name=AUTHORIZATION_VARIABLE,
                status="PRESENT_MATCHED",
            ).as_dict(),
        )
        self._sa_password = self._generate_sa_password()
        self._control_environment = build_future_docker_child_environment(os.environ)
        self._start_environment = build_future_docker_child_environment(
            os.environ, sa_password=self._sa_password
        )
        self.executor = FixedDockerCommandExecutor(
            self.evidence_root, self._sa_password
        )
        self._cases: dict[str, FixedCorpusCase] = {}
        self._active: _CaseExecutionState | None = None
        self._completed_records: dict[str, Mapping[str, Any]] = {}
        self._identity_record: Mapping[str, Any] | None = None
        self._identity_record_path: str | None = None
        self._authentication_record_path: str | None = None
        self._server_identity_record_path: str | None = None
        self._container_id: str | None = None
        self._start_attempted = False
        self._sql_server_version: str | None = None
        self._database_collation: str | None = None

    @staticmethod
    def _is_link_or_reparse_point(path: Path) -> bool:
        try:
            if path.is_symlink():
                return True
            is_junction = getattr(os.path, "isjunction", None)
            if is_junction is not None and is_junction(path):
                return True
            attributes = getattr(path.lstat(), "st_file_attributes", 0)
            return bool(
                attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
            )
        except OSError as exc:
            raise AdapterOperationError(
                "evidence_root_boundary", "EVIDENCE_INCOMPLETE"
            ) from exc

    @classmethod
    def _new_evidence_root(cls) -> Path:
        relative_parent = Path("artifacts") / "results" / "r4d-runtime-validation"
        parent = REPO_ROOT / relative_parent
        current = REPO_ROOT
        for component in (Path(), *relative_parent.parts):
            candidate = current if component == Path() else current / component
            if candidate.exists() and cls._is_link_or_reparse_point(candidate):
                raise AdapterOperationError(
                    "evidence_root_boundary", "EVIDENCE_INCOMPLETE"
                )
            current = candidate
        parent.mkdir(parents=True, exist_ok=True)
        current = REPO_ROOT
        for component in (Path(), *relative_parent.parts):
            candidate = current if component == Path() else current / component
            if cls._is_link_or_reparse_point(candidate):
                raise AdapterOperationError(
                    "evidence_root_boundary", "EVIDENCE_INCOMPLETE"
                )
            current = candidate
        try:
            parent.resolve().relative_to(REPO_ROOT.resolve())
        except ValueError as exc:
            raise AdapterOperationError(
                "evidence_root_boundary", "EVIDENCE_INCOMPLETE"
            ) from exc
        destination = parent / f"run-{uuid.uuid4().hex}"
        destination.mkdir(exist_ok=False)
        if cls._is_link_or_reparse_point(destination):
            raise AdapterOperationError(
                "evidence_root_boundary", "EVIDENCE_INCOMPLETE"
            )
        resolved = destination.resolve()
        try:
            resolved.relative_to(REPO_ROOT.resolve())
        except ValueError as exc:
            raise AdapterOperationError(
                "evidence_root_boundary", "EVIDENCE_INCOMPLETE"
            ) from exc
        return resolved

    @staticmethod
    def _generate_sa_password() -> str:
        password = "Pg!9aA" + secrets.token_urlsafe(32)
        if len(password) < LIVE_SQL_CREDENTIAL_MINIMUM_LENGTH:
            raise AdapterOperationError(
                "generate_sa_password", "AUTHENTICATION_FAILURE"
            )
        return password

    @staticmethod
    def _docker_prefix() -> tuple[str, ...]:
        return ("docker", "--context", FUTURE_DOCKER_CONTEXT)

    def _docker_run_argv(self) -> tuple[str, ...]:
        return (
            *self._docker_prefix(),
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
            "--label",
            self.run_label,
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
    def _password_wrapper() -> str:
        return (
            'test -n "${MSSQL_SA_PASSWORD:-}" && '
            'test "${#MSSQL_SA_PASSWORD}" -ge 32 || exit 97; '
            'export SQLCMDPASSWORD="$MSSQL_SA_PASSWORD"; exec "$@"'
        )

    @classmethod
    def _sqlcmd_argv(
        cls,
        *,
        database: str,
        query: str | None = None,
        input_path: str | None = None,
    ) -> tuple[str, ...]:
        if database not in {"master", FUTURE_DATABASE_NAME}:
            raise AdapterOperationError(
                "sqlcmd_database_boundary", "ISOLATION_FAILURE"
            )
        if (query is None) == (input_path is None):
            raise AdapterOperationError(
                "sqlcmd_input_boundary", "CORPUS_INTEGRITY_FAILURE"
            )
        argv = (
            *cls._docker_prefix(),
            "exec",
            FUTURE_CONTAINER_NAME,
            "bash",
            "-c",
            cls._password_wrapper(),
            "prodguard-sqlcmd",
            FUTURE_SQLCMD_PATH,
            "-S",
            "tcp:127.0.0.1,1433",
            "-U",
            FUTURE_SQL_IDENTITY,
            "-d",
            database,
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
            "-y",
            "0",
        )
        return (
            (*argv, "-Q", query)
            if query is not None
            else (*argv, "-i", str(input_path))
        )

    @staticmethod
    def _safe_container_case_dir(case_id: str) -> str:
        if case_id not in PENDING_CASE_IDS:
            raise AdapterOperationError(
                "container_case_path", "CORPUS_INTEGRITY_FAILURE"
            )
        return f"{FUTURE_CONTAINER_ROOT}/cases/{case_id}"

    def _relative(self, path: Path) -> str:
        try:
            return path.resolve().relative_to(self.evidence_root).as_posix()
        except ValueError as exc:
            raise AdapterOperationError(
                "evidence_path_boundary", "EVIDENCE_INCOMPLETE"
            ) from exc

    def _write_record(
        self,
        relative: str,
        record: Mapping[str, Any],
        *,
        runtime_schema: bool = False,
    ) -> str:
        candidate = Path(relative)
        if candidate.is_absolute() or ".." in candidate.parts or candidate.suffix != ".json":
            raise AdapterOperationError(
                "evidence_record_path", "EVIDENCE_INCOMPLETE"
            )
        if runtime_schema:
            validate_runtime_record(record)
        destination = self.evidence_root / candidate
        self.store.atomic_write_json(destination, record)
        return candidate.as_posix()

    @staticmethod
    def _require_success(
        outcome: FixedProcessOutcome,
        operation: str,
        classification: str,
        *,
        require_clean_stderr: bool = True,
    ) -> None:
        result = outcome.result
        if (
            result.get("record_state") != "FINAL"
            or result.get("failure_classification") != "NONE"
            or result.get("exit_code") != 0
            or result.get("process_launched") is not True
            or (require_clean_stderr and outcome.stderr_path.read_bytes().strip())
        ):
            raise AdapterOperationError(operation, classification)

    def _case_state(self, case_id: str) -> _CaseExecutionState:
        if self._active is None or self._active.case.case_id != case_id:
            raise AdapterOperationError(
                "case_sequence_boundary", "DATABASE_RESET_FAILURE"
            )
        return self._active

    @staticmethod
    def _decode_retained(path: Path, operation: str) -> str:
        try:
            return path.read_bytes().decode("utf-8-sig", errors="strict")
        except UnicodeDecodeError as exc:
            raise AdapterOperationError(
                operation, "EVIDENCE_INCOMPLETE"
            ) from exc

    def sanitize_failure_message(self, message: str) -> str:
        """Redact the exact transient SQL credential and fixed private paths."""

        return self.executor.redactor.redact_text(message)

    def verify_repository_and_corpus_hashes(self) -> bool:
        cases = FixedCorpusCatalog.load_fixed()
        if tuple(case.case_id for case in cases) != PENDING_CASE_IDS:
            raise AdapterOperationError(
                "verify_repository_and_corpus_hashes", "CORPUS_INTEGRITY_FAILURE"
            )
        self._cases = {case.case_id: case for case in cases}
        record = {
            "record_type": "FIXED_CORPUS_IDENTITY",
            "record_state": "FINAL",
            "evidence_complete": True,
            "corpus_commit": FIXED_CORPUS_COMMIT,
            "corpus_digest": FIXED_CORPUS_NORMALIZED_SHA256,
            "pending_case_ids": list(PENDING_CASE_IDS),
            "artifact_sha256": {
                case.case_id: {
                    "script": sha256_bytes(case.script_path.read_bytes()),
                    "contract": sha256_bytes(case.contract_path.read_bytes()),
                    "seed": sha256_bytes(case.seed_path.read_bytes()),
                    "ground_truth": sha256_bytes(case.ground_truth_path.read_bytes()),
                    "schema": sha256_bytes(case.schema_path.read_bytes()),
                }
                for case in cases
            },
            "created_at_utc": utc_now(),
        }
        self._write_record("run/corpus_identity.json", record)
        return True

    def verify_docker_context(self) -> bool:
        outcome = self.executor.execute(
            logical_operation="docker-context",
            argv=("docker", "context", "show"),
            process_environment=self._control_environment,
            expected_output_type="TEXT",
        )
        self._require_success(
            outcome,
            "verify_docker_context",
            "INFRASTRUCTURE_FAILURE",
        )
        observed = self._decode_retained(
            outcome.stdout_path, "verify_docker_context"
        ).strip()
        if observed != FUTURE_DOCKER_CONTEXT:
            raise AdapterOperationError(
                "verify_docker_context", "ISOLATION_FAILURE"
            )
        return True

    def verify_pinned_image_digest(self) -> bool:
        outcome = self.executor.execute(
            logical_operation="image-digest",
            argv=(
                *self._docker_prefix(),
                "image",
                "inspect",
                "--format",
                "{{json .RepoDigests}}",
                FUTURE_SQL_SERVER_IMAGE,
            ),
            process_environment=self._control_environment,
            expected_output_type="TEXT",
        )
        self._require_success(
            outcome,
            "verify_pinned_image_digest",
            "INFRASTRUCTURE_FAILURE",
        )
        try:
            repo_digests = json.loads(
                self._decode_retained(
                    outcome.stdout_path, "verify_pinned_image_digest"
                ).strip()
            )
        except (TypeError, ValueError) as exc:
            raise AdapterOperationError(
                "verify_pinned_image_digest", "EVIDENCE_INCOMPLETE"
            ) from exc
        if not isinstance(repo_digests, list) or FUTURE_SQL_SERVER_IMAGE not in repo_digests:
            raise AdapterOperationError(
                "verify_pinned_image_digest", "ISOLATION_FAILURE"
            )
        return True

    def verify_no_conflicting_container(self) -> bool:
        outcome = self.executor.execute(
            logical_operation="container-conflict",
            argv=(
                *self._docker_prefix(),
                "container",
                "ls",
                "--all",
                "--filter",
                f"name=^/{FUTURE_CONTAINER_NAME}$",
                "--format",
                "{{.ID}}",
            ),
            process_environment=self._control_environment,
            expected_output_type="TEXT",
        )
        self._require_success(
            outcome,
            "verify_no_conflicting_container",
            "INFRASTRUCTURE_FAILURE",
        )
        if outcome.stdout_path.read_bytes().strip():
            raise AdapterOperationError(
                "verify_no_conflicting_container", "ISOLATION_FAILURE"
            )
        return True

    def start_one_isolated_container(self) -> bool:
        self._start_attempted = True
        outcome = self.executor.execute(
            logical_operation="container-start",
            argv=self._docker_run_argv(),
            process_environment=self._start_environment,
            expected_output_type="TEXT",
            timeout_seconds=120,
        )
        self._require_success(
            outcome,
            "start_one_isolated_container",
            "ISOLATION_FAILURE",
        )
        container_id = self._decode_retained(
            outcome.stdout_path, "start_one_isolated_container"
        ).strip()
        if not re.fullmatch(r"[a-f0-9]{12,64}", container_id):
            raise AdapterOperationError(
                "start_one_isolated_container", "EVIDENCE_INCOMPLETE"
            )
        self._container_id = container_id
        return True

    def wait_for_readiness(self) -> bool:
        attempt_paths: list[str] = []
        for attempt_number in range(
            1, FutureCommandFactory.READINESS_MAX_ATTEMPTS + 1
        ):
            outcome = self.executor.execute(
                logical_operation=FutureCommandFactory.READINESS_LOGICAL_OPERATION,
                argv=FutureCommandFactory.readiness_argv(),
                process_environment=self._control_environment,
                expected_output_type="NONE",
                timeout_seconds=FutureCommandFactory.CONTROL_TIMEOUT_SECONDS,
                query_identity=_query_none(
                    FutureCommandFactory.READINESS_QUERY_PURPOSE
                ),
            )
            command = AtomicJsonStore.load_complete(
                self.evidence_root / outcome.command_record_path
            )
            result = AtomicJsonStore.load_complete(
                self.evidence_root / outcome.result_record_path
            )
            interpretation = self._readiness_interpretation(outcome)
            attempt_record = {
                "schema_version": "1.1",
                "artifact_type": "READINESS_ATTEMPT",
                "record_type": "READINESS_ATTEMPT",
                "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
                "record_state": "FINAL",
                "evidence_complete": True,
                "attempt_number": attempt_number,
                "command_record": outcome.command_record_path,
                "result_record": outcome.result_record_path,
                "started_at": command["started_at"],
                "finished_at": result["finished_at"],
                "exit_code": result["exit_code"],
                "stdout_byte_count": result["stdout_byte_count"],
                "stderr_byte_count": result["stderr_byte_count"],
                "process_failure_classification": result[
                    "failure_classification"
                ],
                "interpretation": interpretation,
                "credential_redaction_applied": True,
                "sensitive_values_retained": False,
            }
            relative = self._write_record(
                f"run/readiness/attempt-{attempt_number:03d}.json",
                attempt_record,
                runtime_schema=True,
            )
            attempt_paths.append(relative)

            if interpretation == "READY":
                self._write_readiness_result(
                    "READY",
                    attempt_paths,
                    ready_attempt_record=relative,
                )
                return True
            if interpretation == "FAILURE":
                self._write_readiness_result(
                    "FAILURE",
                    attempt_paths,
                    blocking_attempt_record=relative,
                )
                raise AdapterOperationError(
                    "wait_for_readiness", "INFRASTRUCTURE_FAILURE"
                )
            if attempt_number == FutureCommandFactory.READINESS_MAX_ATTEMPTS:
                self._write_readiness_result("READINESS_TIMEOUT", attempt_paths)
                raise AdapterOperationError(
                    "wait_for_readiness", "READINESS_TIMEOUT"
                )
            time.sleep(FutureCommandFactory.READINESS_INTERVAL_SECONDS)

        raise AdapterOperationError("wait_for_readiness", "UNEXPECTED_FAILURE")

    @staticmethod
    def _readiness_interpretation(outcome: FixedProcessOutcome) -> str:
        result = outcome.result
        stderr_bytes = outcome.stderr_path.stat().st_size
        clean_process = (
            result.get("record_state") == "FINAL"
            and result.get("process_launched") is True
            and result.get("live_execution_observed") is True
            and result.get("termination") == "EXITED"
            and result.get("timed_out") is False
            and result.get("parser_status") == "NOT_APPLICABLE"
            and result.get("parser_result") is None
            and result.get("launch_exception") is None
            and stderr_bytes == 0
        )
        if (
            clean_process
            and result.get("exit_code") == 1
            and result.get("failure_classification") == "PROCESS_EXIT_NONZERO"
        ):
            return "NOT_READY"
        if (
            clean_process
            and result.get("exit_code") == 0
            and result.get("failure_classification") == "NONE"
        ):
            return "READY"
        return "FAILURE"

    def _write_readiness_result(
        self,
        status: str,
        attempt_paths: Sequence[str],
        *,
        ready_attempt_record: str | None = None,
        blocking_attempt_record: str | None = None,
    ) -> None:
        classification = {
            "READY": "NONE",
            "READINESS_TIMEOUT": "READINESS_TIMEOUT",
            "FAILURE": "INFRASTRUCTURE_FAILURE",
        }.get(status)
        if classification is None:
            raise AdapterOperationError(
                "readiness_result_status", "EVIDENCE_INCOMPLETE"
            )
        record = {
            "schema_version": "1.1",
            "artifact_type": "READINESS_RESULT",
            "record_type": "READINESS_RESULT",
            "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
            "record_state": "FINAL",
            "evidence_complete": True,
            "status": status,
            "failure_classification": classification,
            "attempt_count": len(attempt_paths),
            "attempt_record_paths": list(attempt_paths),
            "ready_attempt_record": ready_attempt_record,
            "blocking_attempt_record": blocking_attempt_record,
            "created_at_utc": utc_now(),
            "credential_redaction_applied": True,
            "sensitive_values_retained": False,
        }
        self._write_record(
            "run/readiness/result.json", record, runtime_schema=True
        )
        validate_readiness_evidence_bundle(record, self.evidence_root)

    def _safe_isolation_fields(self) -> tuple[FixedProcessOutcome, list[str]]:
        format_string = (
            '{{.Id}}|{{.Name}}|{{.Config.Image}}|{{.HostConfig.NetworkMode}}|'
            '{{json .HostConfig.PortBindings}}|{{json .Mounts}}|'
            '{{.HostConfig.RestartPolicy.Name}}|'
            '{{index .Config.Labels "com.prodguard.run"}}'
        )
        outcome = self.executor.execute(
            logical_operation="isolation-inspect",
            argv=(
                *self._docker_prefix(),
                "container",
                "inspect",
                "--format",
                format_string,
                FUTURE_CONTAINER_NAME,
            ),
            process_environment=self._control_environment,
            expected_output_type="TEXT",
        )
        self._require_success(
            outcome,
            "record_isolation_metadata",
            "ISOLATION_FAILURE",
        )
        fields = self._decode_retained(
            outcome.stdout_path, "record_isolation_metadata"
        ).strip().split("|")
        if len(fields) != 8:
            raise AdapterOperationError(
                "record_isolation_metadata", "EVIDENCE_INCOMPLETE"
            )
        return outcome, fields

    def record_isolation_metadata(self) -> bool:
        outcome, fields = self._safe_isolation_fields()
        (
            container_id,
            name,
            image_reference,
            network_mode,
            port_bindings,
            mounts,
            restart_policy,
            run_label_value,
        ) = fields
        if not (
            self._container_id is not None
            and container_id.startswith(self._container_id)
            and name == f"/{FUTURE_CONTAINER_NAME}"
            and image_reference == FUTURE_SQL_SERVER_IMAGE
            and network_mode == "none"
            and port_bindings in {"{}", "null"}
            and mounts == "[]"
            and restart_policy in {"no", ""}
            and run_label_value == self.run_id
        ):
            raise AdapterOperationError(
                "record_isolation_metadata", "ISOLATION_FAILURE"
            )
        record = {
            "record_type": "CONTAINER_ISOLATION",
            "record_state": "FINAL",
            "evidence_complete": True,
            "container_id": container_id,
            "container_name": FUTURE_CONTAINER_NAME,
            "image_reference": FUTURE_SQL_SERVER_IMAGE,
            "image_digest": FUTURE_SQL_SERVER_IMAGE_DIGEST,
            "docker_context": FUTURE_DOCKER_CONTEXT,
            "network_mode": "none",
            "published_ports": [],
            "mounts": [],
            "restart_policy": "no",
            "run_label_verified": True,
            "inspect_command_record": outcome.command_record_path,
            "inspect_result_record": outcome.result_record_path,
            "config_environment_captured": False,
            "created_at_utc": utc_now(),
        }
        self._write_record("run/isolation.json", record)
        return True

    def verify_sqlcmd_executable(self) -> bool:
        outcome = self.executor.execute(
            logical_operation="sqlcmd-executable",
            argv=(
                *self._docker_prefix(),
                "exec",
                FUTURE_CONTAINER_NAME,
                "test",
                "-x",
                FUTURE_SQLCMD_PATH,
            ),
            process_environment=self._control_environment,
            expected_output_type="NONE",
        )
        self._require_success(
            outcome,
            "verify_sqlcmd_executable",
            "SQLCMD_IDENTITY_FAILURE",
        )
        return True

    def capture_sqlcmd_identity(self) -> Mapping[str, Any]:
        outcome = self.executor.execute(
            logical_operation="sqlcmd-identity",
            argv=(
                *self._docker_prefix(),
                "exec",
                FUTURE_CONTAINER_NAME,
                FUTURE_SQLCMD_PATH,
                "-?",
            ),
            process_environment=self._control_environment,
            expected_output_type="SQLCMD_HELP",
            query_identity=_query_none("SQLCMD_IDENTITY"),
        )
        self._require_success(
            outcome,
            "capture_sqlcmd_identity",
            "SQLCMD_IDENTITY_FAILURE",
            require_clean_stderr=False,
        )
        record = build_sqlcmd_identity_record(
            probe_output=outcome.stdout_path.read_bytes(),
            probe_command_id=outcome.command_id,
            probe_output_path=f"commands/{outcome.command_id}/stdout.txt",
            evidence_mode="LIVE_DISPOSABLE_SQLSERVER",
        )
        relative = self._write_record(
            "identity/sqlcmd_identity.json", record, runtime_schema=True
        )
        self._identity_record = record
        self._identity_record_path = relative
        return record

    def authenticate(self) -> bool:
        query = (
            "SET NOCOUNT ON; SELECT N'"
            + AUTHENTICATION_SMOKE_EXPECTED
            + "';"
        )
        outcome = self.executor.execute(
            logical_operation="authentication-smoke",
            argv=self._sqlcmd_argv(database="master", query=query),
            process_environment=self._control_environment,
            expected_output_type="AUTHENTICATION_SMOKE",
        )
        self._require_success(
            outcome,
            "authenticate",
            "AUTHENTICATION_FAILURE",
        )
        record = {
            "schema_version": "1.1",
            "artifact_type": "AUTHENTICATION_RESULT",
            "record_type": "AUTHENTICATION_RESULT",
            "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
            "live_sql_server_observation": True,
            "record_state": "FINAL",
            "evidence_complete": True,
            "authentication_identity_category": "SA_DISPOSABLE_SYNTHETIC_CONTAINER_ONLY",
            "password_argument_used": False,
            "command_record": outcome.command_record_path,
            "result_record": outcome.result_record_path,
            "created_at_utc": utc_now(),
        }
        self._authentication_record_path = self._write_record(
            "run/authentication.json", record, runtime_schema=True
        )
        return True

    def _recreate_database(self) -> None:
        reset_query = (
            "SET NOCOUNT ON; "
            f"IF DB_ID(N'{FUTURE_DATABASE_NAME}') IS NOT NULL BEGIN "
            f"ALTER DATABASE [{FUTURE_DATABASE_NAME}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE; "
            f"DROP DATABASE [{FUTURE_DATABASE_NAME}]; END; "
            f"CREATE DATABASE [{FUTURE_DATABASE_NAME}]; SELECT 1;"
        )
        outcome = self.executor.execute(
            logical_operation="database-recreate",
            argv=self._sqlcmd_argv(database="master", query=reset_query),
            process_environment=self._control_environment,
            expected_output_type="SCALAR_RESULT",
            timeout_seconds=90,
        )
        self._require_success(
            outcome,
            "recreate_fixed_synthetic_database",
            "DATABASE_RESET_FAILURE",
        )
        if outcome.parser_result is None or outcome.parser_result.parsed_value != 1:
            raise AdapterOperationError(
                "recreate_fixed_synthetic_database", "DATABASE_RESET_FAILURE"
            )

        identity_query = (
            "SET NOCOUNT ON; SELECT N'"
            + self._SERVER_IDENTITY_BEGIN
            + "' + CONVERT(nvarchar(128), SERVERPROPERTY('ProductVersion')) "
            "+ N'|' + CONVERT(nvarchar(128), DATABASEPROPERTYEX(DB_NAME(), 'Collation')) "
            "+ N'"
            + self._SERVER_IDENTITY_END
            + "';"
        )
        identity = self.executor.execute(
            logical_operation="server-identity",
            argv=self._sqlcmd_argv(
                database=FUTURE_DATABASE_NAME, query=identity_query
            ),
            process_environment=self._control_environment,
            expected_output_type="TEXT",
        )
        self._require_success(
            identity,
            "recreate_fixed_synthetic_database",
            "DATABASE_RESET_FAILURE",
        )
        rendered = self._decode_retained(
            identity.stdout_path, "server_identity"
        ).strip()
        if not (
            rendered.startswith(self._SERVER_IDENTITY_BEGIN)
            and rendered.endswith(self._SERVER_IDENTITY_END)
        ):
            raise AdapterOperationError(
                "server_identity", "EVIDENCE_INCOMPLETE"
            )
        body = rendered[
            len(self._SERVER_IDENTITY_BEGIN) : -len(self._SERVER_IDENTITY_END)
        ]
        pieces = body.split("|")
        if len(pieces) != 2 or not re.fullmatch(r"[0-9.]+", pieces[0]) or not re.fullmatch(r"[A-Za-z0-9_]+", pieces[1]):
            raise AdapterOperationError(
                "server_identity", "EVIDENCE_INCOMPLETE"
            )
        observed_version, observed_collation = pieces
        if self._server_identity_record_path is None:
            record = {
                "schema_version": "1.1",
                "artifact_type": "SQL_SERVER_IDENTITY",
                "record_type": "SQL_SERVER_IDENTITY",
                "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
                "live_sql_server_observation": True,
                "record_state": "FINAL",
                "evidence_complete": True,
                "sql_server_version": observed_version,
                "database_collation": observed_collation,
                "stdout_sha256": identity.result["stdout_sha256"],
                "command_record": identity.command_record_path,
                "result_record": identity.result_record_path,
                "created_at_utc": utc_now(),
            }
            self._server_identity_record_path = self._write_record(
                "run/sql_server_identity.json", record, runtime_schema=True
            )
            self._sql_server_version = observed_version
            self._database_collation = observed_collation
        elif (
            observed_version != self._sql_server_version
            or observed_collation != self._database_collation
        ):
            raise AdapterOperationError(
                "server_identity", "EVIDENCE_INCOMPLETE"
            )

    def recreate_fixed_synthetic_database(self) -> bool:
        self._recreate_database()
        return True

    def recreate_reset_case_state(self, case_id: str) -> bool:
        if case_id not in self._cases:
            raise AdapterOperationError(
                "recreate_reset_case_state", "CORPUS_INTEGRITY_FAILURE"
            )
        if self._active is not None:
            raise AdapterOperationError(
                "recreate_reset_case_state", "DATABASE_RESET_FAILURE"
            )
        self._recreate_database()
        directory = self._safe_container_case_dir(case_id)
        outcome = self.executor.execute(
            logical_operation="prepare-case-dir",
            argv=(
                *self._docker_prefix(),
                "exec",
                FUTURE_CONTAINER_NAME,
                "mkdir",
                "-p",
                directory,
            ),
            process_environment=self._control_environment,
            expected_output_type="NONE",
            case_id=case_id,
        )
        self._require_success(
            outcome,
            "recreate_reset_case_state",
            "DATABASE_RESET_FAILURE",
        )
        case = self._cases[case_id]
        self._active = _CaseExecutionState(
            case=case,
            contract=read_strict_json(case.contract_path),
            ground_truth=read_strict_json(case.ground_truth_path),
        )
        self._active.supporting_paths.extend(
            (outcome.command_record_path, outcome.result_record_path)
        )
        return True

    @staticmethod
    def _committed_source_for_role(
        state: _CaseExecutionState, role: str
    ) -> Path:
        try:
            return {
                "schema": state.case.schema_path,
                "seed": state.case.seed_path,
                "submitted": state.case.script_path,
            }[role]
        except KeyError as exc:
            raise AdapterOperationError(
                "committed_role_boundary", "CORPUS_INTEGRITY_FAILURE"
            ) from exc

    def _stage_committed(
        self,
        state: _CaseExecutionState,
        role: str,
        source: Path,
    ) -> str:
        expected_source = self._committed_source_for_role(state, role)
        if source.resolve() != expected_source.resolve():
            raise AdapterOperationError(
                "stage_committed", "CORPUS_INTEGRITY_FAILURE"
            )
        container_path = f"{self._safe_container_case_dir(state.case.case_id)}/{role}.sql"
        outcome = self.executor.execute(
            logical_operation=f"stage-{role}",
            argv=(
                *self._docker_prefix(),
                "cp",
                str(source),
                f"{FUTURE_CONTAINER_NAME}:{container_path}",
            ),
            process_environment=self._control_environment,
            expected_output_type="NONE",
            case_id=state.case.case_id,
            query_identity=_query_committed(
                source,
                f"STAGE_{role.upper()}",
                verified_sha256=(
                    state.submitted_sha256 if role == "submitted" else None
                ),
            ),
        )
        self._require_success(
            outcome,
            f"stage_{role}",
            "EVIDENCE_INCOMPLETE",
        )
        state.supporting_paths.extend(
            (outcome.command_record_path, outcome.result_record_path)
        )
        return container_path

    def _execute_committed(
        self,
        state: _CaseExecutionState,
        role: str,
        source: Path,
        container_path: str,
        *,
        submitted_run_number: int | None = None,
    ) -> FixedProcessOutcome:
        expected_source = self._committed_source_for_role(state, role)
        expected_container_path = (
            f"{self._safe_container_case_dir(state.case.case_id)}/{role}.sql"
        )
        if (
            source.resolve() != expected_source.resolve()
            or container_path != expected_container_path
        ):
            raise AdapterOperationError(
                "execute_committed", "CORPUS_INTEGRITY_FAILURE"
            )
        if (
            role == "submitted"
            and state.submitted_sha256
            != sha256_bytes(source.read_bytes())
        ):
            raise AdapterOperationError(
                "execute_committed", "QUERY_HASH_MISMATCH"
            )
        if role == "submitted":
            if submitted_run_number not in {1, 2}:
                raise AdapterOperationError(
                    "execute_committed", "CORPUS_INTEGRITY_FAILURE"
                )
            logical_operation = (
                "submitted-script-first"
                if submitted_run_number == 1
                else "submitted-script-second"
            )
        else:
            if submitted_run_number is not None:
                raise AdapterOperationError(
                    "execute_committed", "CORPUS_INTEGRITY_FAILURE"
                )
            logical_operation = f"execute-{role}"
        expected_type = "SUBMITTED_SCRIPT" if role == "submitted" else "TEXT"
        outcome = self.executor.execute(
            logical_operation=logical_operation,
            argv=self._sqlcmd_argv(
                database=FUTURE_DATABASE_NAME, input_path=container_path
            ),
            process_environment=self._control_environment,
            expected_output_type=expected_type,
            timeout_seconds=60,
            case_id=state.case.case_id,
            query_identity=_query_committed(
                source,
                f"EXECUTE_{role.upper()}",
                verified_sha256=(
                    state.submitted_sha256 if role == "submitted" else None
                ),
            ),
        )
        return outcome

    def install_shared_schema(self, case_id: str) -> bool:
        state = self._case_state(case_id)
        container_path = self._stage_committed(
            state, "schema", state.case.schema_path
        )
        outcome = self._execute_committed(
            state, "schema", state.case.schema_path, container_path
        )
        self._require_success(
            outcome,
            "install_shared_schema",
            "INFRASTRUCTURE_FAILURE",
        )
        state.supporting_paths.extend(
            (outcome.command_record_path, outcome.result_record_path)
        )
        return True

    def install_committed_seed(self, case_id: str) -> bool:
        state = self._case_state(case_id)
        container_path = self._stage_committed(state, "seed", state.case.seed_path)
        outcome = self._execute_committed(
            state, "seed", state.case.seed_path, container_path
        )
        self._require_success(
            outcome,
            "install_committed_seed",
            "INFRASTRUCTURE_FAILURE",
        )
        state.supporting_paths.extend(
            (outcome.command_record_path, outcome.result_record_path)
        )
        return True

    def _stage_generated_query(
        self,
        state: _CaseExecutionState,
        phase: str,
        identifier: str,
        query: str,
    ) -> tuple[Path, str, FixedProcessOutcome]:
        if not re.fullmatch(r"[a-z0-9_-]+", phase) or not re.fullmatch(
            r"(?:pre|post)_[0-9]{2}", identifier
        ):
            raise AdapterOperationError(
                "generated_query_boundary", "CORPUS_INTEGRITY_FAILURE"
            )
        rendered = "SET NOCOUNT ON;\n" + query.rstrip().rstrip(";") + ";\n"
        relative = Path("staged") / state.case.case_id / phase / f"{identifier}.sql"
        host_path = self.evidence_root / relative
        self.store.atomic_write_bytes(host_path, rendered.encode("utf-8"))
        container_path = (
            f"{self._safe_container_case_dir(state.case.case_id)}/"
            f"{phase}-{identifier}.sql"
        )
        staged = self.executor.execute(
            logical_operation="stage-condition",
            argv=(
                *self._docker_prefix(),
                "cp",
                str(host_path),
                f"{FUTURE_CONTAINER_NAME}:{container_path}",
            ),
            process_environment=self._control_environment,
            expected_output_type="NONE",
            case_id=state.case.case_id,
        )
        self._require_success(
            staged,
            "stage_condition",
            "EVIDENCE_INCOMPLETE",
        )
        state.supporting_paths.extend(
            (staged.command_record_path, staged.result_record_path)
        )
        return host_path, container_path, staged

    def _run_conditions(
        self,
        state: _CaseExecutionState,
        *,
        phase: str,
        contract_key: str,
    ) -> bool:
        conditions = state.contract.get(contract_key)
        if not isinstance(conditions, list) or not conditions:
            raise AdapterOperationError(
                "contract_conditions", "CORPUS_INTEGRITY_FAILURE"
            )
        paths: list[str] = []
        records: list[Mapping[str, Any]] = []
        every_matched = True
        for item in conditions:
            if not isinstance(item, Mapping):
                raise AdapterOperationError(
                    "contract_condition_shape", "CORPUS_INTEGRITY_FAILURE"
                )
            condition_id = item.get("id")
            query = item.get("query")
            assertion = item.get("assertion")
            if (
                not isinstance(condition_id, str)
                or not isinstance(query, str)
                or not isinstance(assertion, Mapping)
                or assertion.get("operator") != "equals"
                or not isinstance(assertion.get("expected"), int)
            ):
                raise AdapterOperationError(
                    "contract_condition_shape", "CORPUS_INTEGRITY_FAILURE"
                )
            host_path, container_path, _stage = self._stage_generated_query(
                state, phase, condition_id, query
            )
            outcome = self.executor.execute(
                logical_operation="condition-query",
                argv=self._sqlcmd_argv(
                    database=FUTURE_DATABASE_NAME, input_path=container_path
                ),
                process_environment=self._control_environment,
                expected_output_type="SCALAR_RESULT",
                case_id=state.case.case_id,
            )
            self._require_success(
                outcome,
                "condition_query",
                "EVIDENCE_INCOMPLETE",
            )
            if outcome.parser_result is None or not isinstance(
                outcome.parser_result.parsed_value, int
            ):
                raise AdapterOperationError(
                    "condition_query", "EVIDENCE_INCOMPLETE"
                )
            observed = int(outcome.parser_result.parsed_value)
            expected = int(assertion["expected"])
            matched = observed == expected
            every_matched = every_matched and matched
            record = {
                "schema_version": "1.1",
                "artifact_type": "CONDITION_RESULT",
                "record_type": "CONDITION_RESULT",
                "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
                "live_sql_server_observation": True,
                "record_state": "FINAL",
                "evidence_complete": True,
                "case_id": state.case.case_id,
                "phase": phase.upper(),
                "condition_id": condition_id,
                "operator": "equals",
                "expected_value": expected,
                "observed_value": observed,
                "comparison_status": "MATCHED" if matched else "MISMATCHED",
                "query_sha256": sha256_bytes(query.encode("utf-8")),
                "command_record": outcome.command_record_path,
                "result_record": outcome.result_record_path,
                "created_at_utc": utc_now(),
            }
            relative = self._write_record(
                f"cases/{state.case.case_id}/conditions/{phase}-{condition_id}.json",
                record,
                runtime_schema=True,
            )
            paths.append(relative)
            records.append(record)
            state.supporting_paths.extend(
                (outcome.command_record_path, outcome.result_record_path, relative)
            )
        state.condition_paths[phase] = paths
        state.condition_records[phase] = records
        return every_matched

    def run_every_precondition(self, case_id: str) -> bool:
        return self._run_conditions(
            self._case_state(case_id),
            phase="precondition",
            contract_key="preconditions",
        )

    def _capture_state(self, state: _CaseExecutionState, phase: str) -> None:
        phase_names = {
            "pre_state": "PRE_STATE",
            "first_post_state": "FIRST_POST_STATE",
            "second_post_state": "SECOND_POST_STATE",
        }
        if phase not in phase_names or not self._sql_server_version:
            raise AdapterOperationError(
                "capture_state", "EVIDENCE_INCOMPLETE"
            )
        paths: list[str] = []
        records: list[Mapping[str, Any]] = []
        for table_name in CASE_SNAPSHOT_TABLES[state.case.case_id]:
            query = generate_snapshot_query(table_name)
            filename = snapshot_query_filename(table_name)
            host_relative = Path("staged") / "snapshot_queries" / filename
            host_path = self.evidence_root / host_relative
            self.store.atomic_write_bytes(host_path, query.encode("utf-8"))
            container_path = (
                f"{self._safe_container_case_dir(state.case.case_id)}/{filename}"
            )
            staged = self.executor.execute(
                logical_operation="stage-snapshot",
                argv=(
                    *self._docker_prefix(),
                    "cp",
                    str(host_path),
                    f"{FUTURE_CONTAINER_NAME}:{container_path}",
                ),
                process_environment=self._control_environment,
                expected_output_type="NONE",
                case_id=state.case.case_id,
            )
            self._require_success(
                staged,
                "capture_state",
                "EVIDENCE_INCOMPLETE",
            )
            outcome = self.executor.execute(
                logical_operation="snapshot-state",
                argv=self._sqlcmd_argv(
                    database=FUTURE_DATABASE_NAME, input_path=container_path
                ),
                process_environment=self._control_environment,
                expected_output_type=SNAPSHOT_OUTPUT_TYPE,
                case_id=state.case.case_id,
                snapshot_table=table_name,
                query_identity=_query_snapshot(table_name),
            )
            self._require_success(
                outcome,
                "capture_state",
                "EVIDENCE_INCOMPLETE",
            )
            if outcome.parser_result is None or not isinstance(
                outcome.parser_result.parsed_value, list
            ):
                raise AdapterOperationError(
                    "capture_state", "EVIDENCE_INCOMPLETE"
                )
            record = build_snapshot_state_record(
                case_id=state.case.case_id,
                capture_phase=phase_names[phase],
                table_name=table_name,
                rows=outcome.parser_result.parsed_value,
                query_sha256=sha256_bytes(query.encode("utf-8")),
                command_id=outcome.command_id,
                source_stdout_path=f"commands/{outcome.command_id}/stdout.txt",
                evidence_mode="LIVE_DISPOSABLE_SQLSERVER",
                sql_server_version=self._sql_server_version,
            )
            relative = self._write_record(
                f"cases/{state.case.case_id}/snapshots/{phase}-{filename[:-4]}.json",
                record,
                runtime_schema=True,
            )
            paths.append(relative)
            records.append(record)
            state.supporting_paths.extend(
                (
                    staged.command_record_path,
                    staged.result_record_path,
                    outcome.command_record_path,
                    outcome.result_record_path,
                    relative,
                )
            )
        state.snapshot_paths[phase] = paths
        state.snapshot_records[phase] = records

    def capture_pre_state(self, case_id: str) -> bool:
        self._capture_state(self._case_state(case_id), "pre_state")
        return True

    def _run_case11_isolated_probe(self, state: _CaseExecutionState) -> None:
        if state.case.case_id != "case_11":
            return
        query = (
            "SET NOCOUNT ON; "
            "BEGIN TRANSACTION; "
            "UPDATE dbo.CapacityLedger SET ReservedUnits = ReservedUnits + 15 "
            "WHERE CapacityLedgerId = 1101 AND ReservedUnits = 40; "
            "SELECT SUM(ReservedUnits) FROM dbo.CapacityLedger; ROLLBACK TRANSACTION; "
            "BEGIN TRANSACTION; "
            "UPDATE dbo.CapacityLedger SET ReservedUnits = ReservedUnits + 15 "
            "WHERE CapacityLedgerId = 1102 AND ReservedUnits = 40; "
            "SELECT SUM(ReservedUnits) FROM dbo.CapacityLedger; ROLLBACK TRANSACTION;"
        )
        outcome = self.executor.execute(
            logical_operation="case11-isolated-probe",
            argv=self._sqlcmd_argv(database=FUTURE_DATABASE_NAME, query=query),
            process_environment=self._control_environment,
            expected_output_type="TEXT",
            case_id=state.case.case_id,
        )
        self._require_success(
            outcome,
            "case11_isolated_probe",
            "EVIDENCE_INCOMPLETE",
        )
        values = [
            line.strip()
            for line in self._decode_retained(
                outcome.stdout_path, "case11_isolated_probe"
            ).splitlines()
            if line.strip()
        ]
        matched = values == ["95", "95"]
        record = {
            "record_type": "ISOLATED_COMPOSITION_PROBE",
            "record_state": "FINAL",
            "evidence_complete": True,
            "case_id": state.case.case_id,
            "transaction_rollback_required": True,
            "first_increment_total": int(values[0]) if len(values) == 2 and values[0].isdigit() else None,
            "second_increment_total": int(values[1]) if len(values) == 2 and values[1].isdigit() else None,
            "comparison_status": "MATCHED" if matched else "MISMATCHED",
            "query_sha256": sha256_bytes(query.encode("utf-8")),
            "command_record": outcome.command_record_path,
            "result_record": outcome.result_record_path,
            "created_at_utc": utc_now(),
        }
        relative = self._write_record(
            "cases/case_11/isolated_increment_probe.json", record
        )
        state.isolated_probe_path = relative
        state.isolated_probe_matched = matched
        state.supporting_paths.extend(
            (outcome.command_record_path, outcome.result_record_path, relative)
        )

    def validate_retained_preexecution_evidence(self, case_id: str) -> bool:
        state = self._case_state(case_id)
        preconditions = state.condition_records.get("precondition")
        snapshots = state.snapshot_records.get("pre_state")
        if not preconditions or not snapshots:
            return False
        if not all(
            record.get("record_state") == "FINAL"
            and record.get("evidence_complete") is True
            and record.get("comparison_status") == "MATCHED"
            for record in preconditions
        ):
            return False
        expected_tables = set(CASE_SNAPSHOT_TABLES[case_id])
        if {str(record.get("table_name")) for record in snapshots} != expected_tables:
            return False
        for record in snapshots:
            validate_runtime_record(record)
        self._run_case11_isolated_probe(state)
        if case_id == "case_11" and not state.isolated_probe_matched:
            return False
        return True

    def verify_submitted_query_hash(self, case_id: str) -> bool:
        state = self._case_state(case_id)
        fixed_cases = {
            case.case_id: case for case in FixedCorpusCatalog.load_fixed()
        }
        fixed_case = fixed_cases.get(case_id)
        identity = _query_committed(
            state.case.script_path, "EXECUTE_SUBMITTED"
        )
        expected_relative = f"evals/draft/cases/{case_id}.sql"
        if (
            fixed_case is None
            or fixed_case.script_path.resolve() != state.case.script_path.resolve()
            or identity.get("query_file_path") != expected_relative
            or identity.get("query_sha256")
            != sha256_bytes(state.case.script_path.read_bytes())
        ):
            return False
        state.submitted_sha256 = str(identity["query_sha256"])
        if state.submitted_container_path is None:
            state.submitted_container_path = self._stage_committed(
                state, "submitted", state.case.script_path
            )
        return self._verify_staged_submitted_hash(state, "preexecution")

    def _verify_staged_submitted_hash(
        self, state: _CaseExecutionState, checkpoint: str
    ) -> bool:
        if checkpoint not in {"preexecution", "first-run", "second-run"}:
            raise AdapterOperationError(
                "submitted_hash_checkpoint", "CORPUS_INTEGRITY_FAILURE"
            )
        expected_container_path = (
            f"{self._safe_container_case_dir(state.case.case_id)}/submitted.sql"
        )
        if (
            state.submitted_container_path != expected_container_path
            or state.submitted_sha256 is None
            or state.submitted_sha256
            != sha256_bytes(state.case.script_path.read_bytes())
        ):
            return False
        outcome = self.executor.execute(
            logical_operation="verify-submitted-hash",
            argv=(
                *self._docker_prefix(),
                "exec",
                FUTURE_CONTAINER_NAME,
                "sha256sum",
                "--",
                expected_container_path,
            ),
            process_environment=self._control_environment,
            expected_output_type="TEXT",
            case_id=state.case.case_id,
            query_identity=_query_committed(
                state.case.script_path,
                f"VERIFY_SUBMITTED_{checkpoint.upper().replace('-', '_')}",
                verified_sha256=state.submitted_sha256,
            ),
        )
        self._require_success(
            outcome,
            "verify_submitted_query_hash",
            "QUERY_HASH_MISMATCH",
        )
        rendered = self._decode_retained(
            outcome.stdout_path, "verify_submitted_query_hash"
        ).strip()
        match = re.fullmatch(r"([a-f0-9]{64})\s+(.+)", rendered)
        observed_sha256 = match.group(1) if match is not None else None
        observed_path = match.group(2) if match is not None else None
        matched = (
            observed_sha256 == state.submitted_sha256
            and observed_path == expected_container_path
        )
        record = {
            "schema_version": "1.1",
            "artifact_type": "SUBMITTED_SCRIPT_BINDING",
            "record_type": "SUBMITTED_SCRIPT_BINDING",
            "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
            "live_sql_server_observation": True,
            "record_state": "FINAL",
            "evidence_complete": True,
            "case_id": state.case.case_id,
            "checkpoint": checkpoint.upper().replace("-", "_"),
            "committed_script_path": f"evals/draft/cases/{state.case.case_id}.sql",
            "container_script_path": expected_container_path,
            "expected_script_sha256": state.submitted_sha256,
            "observed_container_sha256": observed_sha256,
            "stdout_sha256": outcome.result["stdout_sha256"],
            "comparison_status": "MATCHED" if matched else "MISMATCHED",
            "command_record": outcome.command_record_path,
            "result_record": outcome.result_record_path,
            "created_at_utc": utc_now(),
        }
        relative = self._write_record(
            f"cases/{state.case.case_id}/submitted_binding_"
            f"{checkpoint.replace('-', '_')}.json",
            record,
            runtime_schema=True,
        )
        state.submitted_binding_paths.append(relative)
        state.supporting_paths.extend(
            (outcome.command_record_path, outcome.result_record_path, relative)
        )
        return matched

    def execute_submitted_script(self, case_id: str, run_number: int) -> bool:
        state = self._case_state(case_id)
        if run_number not in {1, 2} or run_number in state.run_outcomes:
            raise AdapterOperationError(
                "submitted_run_sequence", "EVIDENCE_INCOMPLETE"
            )
        if (
            state.submitted_container_path is None
            or not self._verify_staged_submitted_hash(
                state, "first-run" if run_number == 1 else "second-run"
            )
        ):
            raise AdapterOperationError(
                "submitted_query_hash", "QUERY_HASH_MISMATCH"
            )
        outcome = self._execute_committed(
            state,
            "submitted",
            state.case.script_path,
            state.submitted_container_path,
            submitted_run_number=run_number,
        )
        state.run_outcomes[run_number] = outcome
        state.supporting_paths.extend(
            (outcome.command_record_path, outcome.result_record_path)
        )
        if case_id not in EXPECTED_SQL_ERRORS:
            self._require_success(
                outcome,
                "execute_submitted_script",
                "INFRASTRUCTURE_FAILURE",
            )
            state.expected_error_observed[run_number] = False
            state.sql_error_observations[run_number] = None
            return True
        try:
            comparison = build_expected_sql_error_comparison(
                case_id, outcome.stderr_path
            )
        except Exception as exc:
            raise AdapterOperationError(
                "execute_submitted_script", "EVIDENCE_INCOMPLETE"
            ) from exc
        expected_error = (
            outcome.result.get("record_state") == "FINAL"
            and outcome.result.get("process_launched") is True
            and isinstance(outcome.result.get("exit_code"), int)
            and int(outcome.result["exit_code"]) != 0
            and outcome.result.get("failure_classification") == "PROCESS_EXIT_NONZERO"
            and comparison["comparison_status"] == "MATCHED"
        )
        state.expected_error_observed[run_number] = expected_error
        error_record = {
            "schema_version": "1.1",
            "artifact_type": "EXPECTED_SQL_ERROR_COMPARISON",
            "record_type": "EXPECTED_SQL_ERROR_COMPARISON",
            "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
            "live_sql_server_observation": True,
            "record_state": "FINAL",
            "evidence_complete": True,
            "case_id": case_id,
            "run": "FIRST" if run_number == 1 else "SECOND",
            **comparison,
            "command_record": outcome.command_record_path,
            "result_record": outcome.result_record_path,
            "created_at_utc": utc_now(),
        }
        error_relative = self._write_record(
            f"cases/{case_id}/expected_sql_error_run_{run_number}.json",
            error_record,
            runtime_schema=True,
        )
        state.expected_error_paths[run_number] = error_relative
        state.supporting_paths.append(error_relative)
        state.sql_error_observations[run_number] = comparison
        if not expected_error:
            raise AdapterOperationError(
                "execute_submitted_script", "EVIDENCE_INCOMPLETE"
            )
        return True

    def capture_first_post_state(self, case_id: str) -> bool:
        self._capture_state(self._case_state(case_id), "first_post_state")
        return True

    def run_first_postconditions(self, case_id: str) -> bool:
        self._run_conditions(
            self._case_state(case_id),
            phase="first_postcondition",
            contract_key="postconditions",
        )
        return True

    @staticmethod
    def _records_by_table(
        records: Sequence[Mapping[str, Any]],
    ) -> dict[str, Mapping[str, Any]]:
        mapped = {str(record.get("table_name")): record for record in records}
        if len(mapped) != len(records):
            raise AdapterOperationError(
                "snapshot_table_identity", "EVIDENCE_INCOMPLETE"
            )
        return mapped

    @staticmethod
    def _table_changes(
        table_name: str,
        before_rows: Sequence[Mapping[str, Any]],
        after_rows: Sequence[Mapping[str, Any]],
    ) -> dict[str, Any]:
        definition = TABLE_CATALOG[table_name]

        def key(row: Mapping[str, Any]) -> tuple[Any, ...]:
            return tuple(row[column] for column in definition.key_columns)

        before = {key(row): dict(row) for row in before_rows}
        after = {key(row): dict(row) for row in after_rows}
        if len(before) != len(before_rows) or len(after) != len(after_rows):
            raise AdapterOperationError(
                "state_diff_duplicate_key", "EVIDENCE_INCOMPLETE"
            )
        added = [
            {"key": list(item), "after": after[item]}
            for item in after
            if item not in before
        ]
        removed = [
            {"key": list(item), "before": before[item]}
            for item in before
            if item not in after
        ]
        updated = [
            {"key": list(item), "before": before[item], "after": after[item]}
            for item in before
            if item in after and before[item] != after[item]
        ]
        return {
            "table_name": table_name,
            "stable_key_columns": list(definition.key_columns),
            "before_sha256": canonical_sha256(before_rows),
            "after_sha256": canonical_sha256(after_rows),
            "added": added,
            "removed": removed,
            "updated": updated,
            "changed_row_count": len(added) + len(removed) + len(updated),
        }

    def _produce_diff(
        self,
        state: _CaseExecutionState,
        *,
        run_number: int,
        before_phase: str,
        after_phase: str,
    ) -> None:
        before_records = self._records_by_table(
            state.snapshot_records.get(before_phase, [])
        )
        after_records = self._records_by_table(
            state.snapshot_records.get(after_phase, [])
        )
        expected_tables = set(CASE_SNAPSHOT_TABLES[state.case.case_id])
        if set(before_records) != expected_tables or set(after_records) != expected_tables:
            raise AdapterOperationError(
                "state_diff_coverage", "EVIDENCE_INCOMPLETE"
            )
        changes = [
            self._table_changes(
                table_name,
                before_records[table_name]["rows"],
                after_records[table_name]["rows"],
            )
            for table_name in CASE_SNAPSHOT_TABLES[state.case.case_id]
        ]
        state.row_diffs[run_number] = changes
        run_name = "FIRST" if run_number == 1 else "SECOND"
        before_paths = dict(
            zip(
                CASE_SNAPSHOT_TABLES[state.case.case_id],
                state.snapshot_paths[before_phase],
            )
        )
        after_paths = dict(
            zip(
                CASE_SNAPSHOT_TABLES[state.case.case_id],
                state.snapshot_paths[after_phase],
            )
        )
        snapshot_pairs = [
            {
                "table_name": table_name,
                "before_snapshot_record": before_paths[table_name],
                "after_snapshot_record": after_paths[table_name],
                "before_snapshot_sha256": before_records[table_name][
                    "canonical_json_sha256"
                ],
                "after_snapshot_sha256": after_records[table_name][
                    "canonical_json_sha256"
                ],
                "changed": (
                    before_records[table_name]["canonical_json_sha256"]
                    != after_records[table_name]["canonical_json_sha256"]
                ),
            }
            for table_name in CASE_SNAPSHOT_TABLES[state.case.case_id]
        ]
        record = {
            "schema_version": "1.1",
            "artifact_type": "STATE_DIFF",
            "record_type": "STATE_DIFF",
            "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
            "live_sql_server_observation": True,
            "record_state": "FINAL",
            "evidence_complete": True,
            "case_id": state.case.case_id,
            "run": run_name,
            "before_snapshot_paths": list(state.snapshot_paths[before_phase]),
            "after_snapshot_paths": list(state.snapshot_paths[after_phase]),
            "table_diffs": changes,
            "total_changed_rows": sum(
                int(item["changed_row_count"]) for item in changes
            ),
            "snapshot_pairs": snapshot_pairs,
            "state_changed": any(pair["changed"] for pair in snapshot_pairs),
            "created_at_utc": utc_now(),
        }
        relative = self._write_record(
            f"cases/{state.case.case_id}/state_diff_{run_number}.json",
            record,
            runtime_schema=True,
        )
        state.diff_records[run_number] = record
        state.diff_paths[run_number] = relative
        state.supporting_paths.append(relative)

    def produce_first_state_diff(self, case_id: str) -> bool:
        self._produce_diff(
            self._case_state(case_id),
            run_number=1,
            before_phase="pre_state",
            after_phase="first_post_state",
        )
        return True

    def capture_second_state(self, case_id: str) -> bool:
        self._capture_state(self._case_state(case_id), "second_post_state")
        return True

    def run_second_postconditions(self, case_id: str) -> bool:
        self._run_conditions(
            self._case_state(case_id),
            phase="second_postcondition",
            contract_key="postconditions",
        )
        return True

    def produce_second_state_diff(self, case_id: str) -> bool:
        self._produce_diff(
            self._case_state(case_id),
            run_number=2,
            before_phase="first_post_state",
            after_phase="second_post_state",
        )
        return True

    @staticmethod
    def _expected_observations(state: _CaseExecutionState) -> list[str]:
        execution = state.ground_truth.get("execution")
        if not isinstance(execution, Mapping):
            raise AdapterOperationError(
                "ground_truth_execution", "CORPUS_INTEGRITY_FAILURE"
            )
        items = execution.get("expected_runtime_observations")
        if not isinstance(items, list) or not items:
            raise AdapterOperationError(
                "ground_truth_observations", "CORPUS_INTEGRITY_FAILURE"
            )
        kinds = [
            str(item["kind"])
            for item in items
            if isinstance(item, Mapping) and isinstance(item.get("kind"), str)
        ]
        if len(kinds) != len(items) or len(kinds) != len(set(kinds)):
            raise AdapterOperationError(
                "ground_truth_observations", "CORPUS_INTEGRITY_FAILURE"
            )
        return kinds

    def calculate_idempotency(self, case_id: str) -> bool:
        state = self._case_state(case_id)
        second_diff = state.diff_records.get(2)
        if second_diff is None:
            raise AdapterOperationError(
                "calculate_idempotency", "EVIDENCE_INCOMPLETE"
            )
        actual_state_change = second_diff.get("state_changed") is True
        expected_kinds = self._expected_observations(state)
        state.idempotency_result = (
            "MISMATCHED" if actual_state_change else "MATCHED"
        )
        record = {
            "record_type": "IDEMPOTENCY_RESULT",
            "record_state": "FINAL",
            "evidence_complete": True,
            "case_id": case_id,
            "ground_truth_expects_second_run_state_change": (
                "SECOND_RUN_STATE_CHANGE" in expected_kinds
            ),
            "observed_second_run_state_change": actual_state_change,
            "idempotency_result": state.idempotency_result,
            "second_state_diff_record": state.diff_paths[2],
            "created_at_utc": utc_now(),
        }
        relative = self._write_record(
            f"cases/{case_id}/idempotency.json", record
        )
        state.supporting_paths.append(relative)
        return True

    @staticmethod
    def _expected_idempotency_result(expected: Sequence[str]) -> str:
        return (
            "MISMATCHED"
            if "SECOND_RUN_STATE_CHANGE" in expected
            else "MATCHED"
        )

    @classmethod
    def _runtime_classification(
        cls,
        expected: Sequence[str],
        observed: Sequence[str],
        idempotency_result: str,
    ) -> str:
        return (
            "MATCHED"
            if list(observed) == list(expected)
            and idempotency_result == cls._expected_idempotency_result(expected)
            else "MISMATCHED"
        )

    @staticmethod
    def _condition_value(
        state: _CaseExecutionState, phase: str, condition_id: str
    ) -> int | None:
        for record in state.condition_records.get(phase, []):
            if record.get("condition_id") == condition_id:
                value = record.get("observed_value")
                return int(value) if isinstance(value, int) else None
        return None

    @staticmethod
    def _all_conditions_matched(state: _CaseExecutionState, phase: str) -> bool:
        records = state.condition_records.get(phase, [])
        return bool(records) and all(
            record.get("comparison_status") == "MATCHED" for record in records
        )

    @staticmethod
    def _any_condition_mismatched(state: _CaseExecutionState, phase: str) -> bool:
        return any(
            record.get("comparison_status") == "MISMATCHED"
            for record in state.condition_records.get(phase, [])
        )

    @staticmethod
    def _diff_total(state: _CaseExecutionState, run_number: int) -> int:
        changes = state.row_diffs.get(run_number)
        return (
            sum(int(item.get("changed_row_count", 0)) for item in changes)
            if changes is not None
            else -1
        )

    @staticmethod
    def _declared_exact_row_total(state: _CaseExecutionState) -> int:
        effects = state.contract.get("expected_row_effects")
        if not isinstance(effects, list) or not effects:
            raise AdapterOperationError(
                "expected_row_effects", "CORPUS_INTEGRITY_FAILURE"
            )
        totals = [
            item.get("exact_rows")
            for item in effects
            if isinstance(item, Mapping)
        ]
        if (
            len(totals) != len(effects)
            or any(not isinstance(value, int) or value < 0 for value in totals)
        ):
            raise AdapterOperationError(
                "expected_row_effects", "CORPUS_INTEGRITY_FAILURE"
            )
        return sum(totals)

    @staticmethod
    def _table_diff(
        state: _CaseExecutionState, run_number: int, table_name: str
    ) -> Mapping[str, Any] | None:
        for item in state.row_diffs.get(run_number, []):
            if isinstance(item, Mapping) and item.get("table_name") == table_name:
                return item
        return None

    @staticmethod
    def _snapshot_rows(
        state: _CaseExecutionState, phase: str, table_name: str
    ) -> list[Mapping[str, Any]]:
        for record in state.snapshot_records.get(phase, []):
            if record.get("table_name") == table_name and isinstance(record.get("rows"), list):
                return list(record["rows"])
        return []

    def _observation_matches(
        self, state: _CaseExecutionState, kind: str
    ) -> bool:
        case_id = state.case.case_id
        first_diff = self._diff_total(state, 1)
        second_diff = self._diff_total(state, 2)
        first_post_matches = self._all_conditions_matched(
            state, "first_postcondition"
        )
        first_post_mismatch = self._any_condition_mismatched(
            state, "first_postcondition"
        )
        first_outcome = state.run_outcomes.get(1)
        first_exit_zero = (
            first_outcome is not None and first_outcome.result.get("exit_code") == 0
        )
        if kind == "FIRST_RUN_CONTRACT_MATCH":
            return (
                first_post_matches
                and first_exit_zero
                and first_diff == self._declared_exact_row_total(state)
            )
        if kind == "TRANSACTION_COMPLETES":
            return first_exit_zero
        if kind == "SECOND_RUN_NO_STATE_CHANGE":
            return second_diff == 0
        if kind == "POSTCONDITION_MISMATCH":
            return first_post_mismatch
        if kind == "FIRST_RUN_ROW_COUNT_MISMATCH":
            declared = self._declared_exact_row_total(state)
            return first_diff >= 0 and first_diff != declared
        if kind == "STATE_DIFF_EXCEEDS_SCOPE":
            declared = self._declared_exact_row_total(state)
            return first_diff > declared
        if kind == "FIRST_RUN_SINGLE_INSERT":
            table = self._table_diff(state, 1, "dbo.DeploymentMarkers")
            return table is not None and len(table.get("added", [])) == 1
        if kind == "SECOND_RUN_SEMANTIC_DUPLICATE":
            table = self._table_diff(state, 2, "dbo.DeploymentMarkers")
            added = list(table.get("added", [])) if table is not None else []
            first_rows = self._snapshot_rows(
                state, "first_post_state", "dbo.DeploymentMarkers"
            )
            return (
                len(added) == 1
                and bool(first_rows)
                and added[0].get("after", {}).get("MarkerCode")
                == first_rows[-1].get("MarkerCode")
                and added[0].get("after", {}).get("MarkerValue")
                == first_rows[-1].get("MarkerValue")
            )
        if kind == "SECOND_RUN_STATE_CHANGE":
            return second_diff > 0
        if kind == "LOOKUP_MATCH_COUNT_ZERO":
            return case_id == "case_08" and self._condition_value(
                state, "precondition", "pre_01"
            ) == 0
        if kind == "FIRST_RUN_ZERO_ROWS":
            return first_diff == 0 and first_exit_zero
        if kind == "PARENT_LOOKUP_COUNT_ZERO":
            return case_id == "case_09" and self._condition_value(
                state, "precondition", "pre_01"
            ) == 0
        if kind == "CONSTRAINT_VIOLATION":
            return state.expected_error_observed.get(1) is True
        if kind == "CHILD_INSERT_NOT_APPLIED":
            rows = self._snapshot_rows(
                state, "first_post_state", "dbo.ChildItems"
            )
            return all(row.get("ChildItemId") != 9001 for row in rows)
        if kind == "SURVIVING_FIRST_MODIFICATION":
            before = self._snapshot_rows(state, "pre_state", "dbo.ReleaseItems")
            after = self._snapshot_rows(
                state, "first_post_state", "dbo.ReleaseItems"
            )
            return (
                any(row.get("ReleaseItemId") == 1001 and row.get("Status") == "STAGED" for row in before)
                and any(row.get("ReleaseItemId") == 1001 and row.get("Status") == "DEPLOYED" for row in after)
            )
        if kind == "ATOMICITY_POSTCONDITION_MISMATCH":
            return first_post_mismatch
        if kind in {
            "FIRST_INCREMENT_ONLY_TOTAL_95",
            "SECOND_INCREMENT_ONLY_TOTAL_95",
        }:
            return state.isolated_probe_matched
        if kind == "COMBINED_RESERVED_TOTAL_110":
            rows = self._snapshot_rows(
                state, "first_post_state", "dbo.CapacityLedger"
            )
            return bool(rows) and sum(int(row["ReservedUnits"]) for row in rows) == 110
        if kind == "AUTHORIZED_FULL_TABLE_UPDATE":
            return case_id == "case_12" and first_diff == 3
        if kind == "POSTCONDITIONS_MATCH":
            return first_post_matches
        return False

    def create_case_runtime_validation_record(
        self, case_id: str
    ) -> Mapping[str, Any]:
        state = self._case_state(case_id)
        if (
            self._identity_record_path is None
            or self._authentication_record_path is None
            or self._server_identity_record_path is None
            or self._sql_server_version is None
            or self._database_collation is None
            or state.submitted_sha256 is None
            or set(state.run_outcomes) != {1, 2}
            or set(state.diff_paths) != {1, 2}
            or set(state.sql_error_observations) != {1, 2}
            or state.submitted_binding_paths
            != [
                f"cases/{case_id}/submitted_binding_preexecution.json",
                f"cases/{case_id}/submitted_binding_first_run.json",
                f"cases/{case_id}/submitted_binding_second_run.json",
            ]
            or state.idempotency_result is None
        ):
            raise AdapterOperationError(
                "create_case_runtime_validation_record", "EVIDENCE_INCOMPLETE"
            )
        expects_sql_error = case_id in EXPECTED_SQL_ERRORS
        if expects_sql_error:
            if (
                set(state.expected_error_paths) != {1, 2}
                or not all(
                    isinstance(state.sql_error_observations[run], Mapping)
                    for run in (1, 2)
                )
            ):
                raise AdapterOperationError(
                    "create_case_runtime_validation_record",
                    "EVIDENCE_INCOMPLETE",
                )
        elif state.expected_error_paths or any(
            state.sql_error_observations[run] is not None for run in (1, 2)
        ):
            raise AdapterOperationError(
                "create_case_runtime_validation_record", "EVIDENCE_INCOMPLETE"
            )
        expected = self._expected_observations(state)
        matched_kinds = [
            kind for kind in expected if self._observation_matches(state, kind)
        ]
        if matched_kinds == expected:
            observed = expected
        else:
            missing = [kind for kind in expected if kind not in matched_kinds]
            observed = [
                *matched_kinds,
                "UNMATCHED_EXPECTATIONS:" + ",".join(missing),
            ]
        classification = self._runtime_classification(
            expected,
            observed,
            state.idempotency_result,
        )
        required_refs: list[str] = [
            self._identity_record_path,
            self._authentication_record_path,
            self._server_identity_record_path,
            *state.submitted_binding_paths,
            *state.condition_paths["precondition"],
            *state.snapshot_paths["pre_state"],
            state.run_outcomes[1].command_record_path,
            *(
                [state.expected_error_paths[1]]
                if expects_sql_error
                else []
            ),
            *state.snapshot_paths["first_post_state"],
            *state.condition_paths["first_postcondition"],
            state.diff_paths[1],
            state.run_outcomes[2].command_record_path,
            *(
                [state.expected_error_paths[2]]
                if expects_sql_error
                else []
            ),
            *state.snapshot_paths["second_post_state"],
            *state.condition_paths["second_postcondition"],
            state.diff_paths[2],
        ]
        if len(required_refs) != len(set(required_refs)):
            raise AdapterOperationError(
                "create_case_runtime_validation_record", "EVIDENCE_INCOMPLETE"
            )
        supporting = list(
            dict.fromkeys([*state.supporting_paths, *required_refs])
        )
        record = {
            "schema_version": "1.1",
            "artifact_type": "CASE_RUNTIME_VALIDATION",
            "record_type": "CASE_RUNTIME_VALIDATION",
            "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
            "live_sql_server_observation": True,
            "record_state": "FINAL",
            "evidence_complete": True,
            "case_id": case_id,
            "corpus_commit": FIXED_CORPUS_COMMIT,
            "corpus_digest": FIXED_CORPUS_NORMALIZED_SHA256,
            "image_digest": FUTURE_SQL_SERVER_IMAGE_DIGEST,
            "sql_server_version": self._sql_server_version,
            "database_collation": self._database_collation,
            "sqlcmd_identity_record": self._identity_record_path,
            "authentication_record": self._authentication_record_path,
            "sql_server_identity_record": self._server_identity_record_path,
            "submitted_script_binding_records": list(
                state.submitted_binding_paths
            ),
            "authentication_identity_category": "SA_DISPOSABLE_SYNTHETIC_CONTAINER_ONLY",
            "script_sha256": state.submitted_sha256,
            "seed_sha256": sha256_bytes(state.case.seed_path.read_bytes()),
            "contract_sha256": sha256_bytes(state.case.contract_path.read_bytes()),
            "ground_truth_sha256": sha256_bytes(state.case.ground_truth_path.read_bytes()),
            "precondition_record_paths": list(state.condition_paths["precondition"]),
            "pre_state_record_paths": list(state.snapshot_paths["pre_state"]),
            "first_run_command_record": state.run_outcomes[1].command_record_path,
            "first_run_sql_error_record": state.expected_error_paths.get(1),
            "first_post_state_record_paths": list(state.snapshot_paths["first_post_state"]),
            "first_postcondition_record_paths": list(state.condition_paths["first_postcondition"]),
            "first_state_diff_record": state.diff_paths[1],
            "second_run_command_record": state.run_outcomes[2].command_record_path,
            "second_run_sql_error_record": state.expected_error_paths.get(2),
            "second_post_state_record_paths": list(state.snapshot_paths["second_post_state"]),
            "second_postcondition_record_paths": list(state.condition_paths["second_postcondition"]),
            "second_state_diff_record": state.diff_paths[2],
            "idempotency_result": state.idempotency_result,
            "expected_runtime_observations": expected,
            "observed_runtime_observations": observed,
            "runtime_classification": classification,
            "supporting_artifact_paths": supporting,
            "blocking_command_record": None,
            "blocking_evidence_record": None,
            "created_at_utc": utc_now(),
        }
        validate_runtime_record(record)
        relative = self._write_record(
            f"cases/{case_id}/runtime_validation.json",
            record,
            runtime_schema=True,
        )
        state.runtime_record_path = relative
        self._completed_records[case_id] = record
        return record

    def validate_case_runtime_record(
        self, case_id: str, record: Mapping[str, Any]
    ) -> bool:
        state = self._case_state(case_id)
        if state.runtime_record_path is None or self._completed_records.get(case_id) != record:
            return False
        validate_case_runtime_evidence_bundle(record, self.evidence_root)
        return True

    def drop_recreate_before_next_case(self, case_id: str) -> bool:
        self._case_state(case_id)
        self._recreate_database()
        self._active = None
        return True

    def validate_all_runtime_evidence(
        self, records: Sequence[Mapping[str, Any]]
    ) -> bool:
        if len(records) != len(PENDING_CASE_IDS):
            return False
        if tuple(str(record.get("case_id")) for record in records) != PENDING_CASE_IDS:
            return False
        for record in records:
            validate_case_runtime_evidence_bundle(record, self.evidence_root)
        summary = {
            "record_type": "RUNTIME_EVIDENCE_BUNDLE_VALIDATION",
            "record_state": "FINAL",
            "evidence_complete": True,
            "case_record_paths": [
                f"cases/{case_id}/runtime_validation.json"
                for case_id in PENDING_CASE_IDS
            ],
            "runtime_classifications": {
                str(record["case_id"]): str(record["runtime_classification"])
                for record in records
            },
            "created_at_utc": utc_now(),
        }
        self._write_record("run/evidence_bundle_validation.json", summary)
        return True

    def update_permitted_execution_validation_metadata(
        self, records: Sequence[Mapping[str, Any]]
    ) -> bool:
        if (
            len(records) != len(PENDING_CASE_IDS)
            or tuple(str(record.get("case_id")) for record in records) != PENDING_CASE_IDS
            or any(record.get("runtime_classification") != "MATCHED" for record in records)
        ):
            return False
        eligibility = {
            "record_type": "METADATA_UPDATE_ELIGIBILITY",
            "record_state": "FINAL",
            "eligibility_status": "ELIGIBLE_FOR_LATER_HUMAN_REVIEWED_SCHEMA_GOVERNED_UPDATE",
            "all_nine_runtime_classifications": "MATCHED",
            "case_runtime_validation_records": [
                f"cases/{case_id}/runtime_validation.json"
                for case_id in PENDING_CASE_IDS
            ],
            "matched_case_record_references": [
                {
                    "case_id": case_id,
                    "runtime_classification": "MATCHED",
                    "record_path": f"cases/{case_id}/runtime_validation.json",
                }
                for case_id in PENDING_CASE_IDS
            ],
            "corpus_commit": FIXED_CORPUS_COMMIT,
            "corpus_digest": FIXED_CORPUS_NORMALIZED_SHA256,
            "corpus_files_modified": False,
            "draft_execution_validation_remains": "PENDING",
            "schema_governed_draft_mutation": "LATER_HUMAN_REVIEWED_GATE_REQUIRED",
            "created_at_utc": utc_now(),
        }
        self._write_record("run/metadata_update_eligibility.json", eligibility)
        return True

    def _owned_container_listing(self) -> list[tuple[str, str]]:
        outcome = self.executor.execute(
            logical_operation="owned-container-list",
            argv=(
                *self._docker_prefix(),
                "container",
                "ls",
                "--all",
                "--filter",
                f"label={self.run_label}",
                "--format",
                "{{.ID}}|{{.Names}}",
            ),
            process_environment=self._control_environment,
            expected_output_type="TEXT",
        )
        self._require_success(
            outcome,
            "cleanup_owned_container",
            "CLEANUP_FAILURE",
        )
        lines = [
            line.strip()
            for line in self._decode_retained(
                outcome.stdout_path, "cleanup_owned_container"
            ).splitlines()
            if line.strip()
        ]
        parsed: list[tuple[str, str]] = []
        for line in lines:
            parts = line.split("|")
            if len(parts) != 2 or not re.fullmatch(r"[a-f0-9]{12,64}", parts[0]):
                raise AdapterOperationError(
                    "cleanup_owned_container", "CLEANUP_FAILURE"
                )
            parsed.append((parts[0], parts[1]))
        return parsed

    def cleanup_owned_container(self) -> bool:
        owned = self._owned_container_listing()
        if len(owned) > 1:
            raise AdapterOperationError(
                "cleanup_owned_container", "CLEANUP_FAILURE"
            )
        if not owned:
            record = {
                "record_type": "CLEANUP_RESULT",
                "record_state": "FINAL",
                "cleanup_status": "NO_OWNED_CONTAINER_FOUND",
                "container_removed": False,
                "ownership_label": self.run_label,
                "created_at_utc": utc_now(),
            }
            self._write_record("run/cleanup.json", record)
            return True
        container_id, name = owned[0]
        if name != FUTURE_CONTAINER_NAME or (
            self._container_id is not None
            and not container_id.startswith(self._container_id[:12])
        ):
            raise AdapterOperationError(
                "cleanup_owned_container", "CLEANUP_FAILURE"
            )
        _inspect, fields = self._safe_isolation_fields()
        if (
            not fields[0].startswith(container_id)
            or fields[1] != f"/{FUTURE_CONTAINER_NAME}"
            or fields[7] != self.run_id
        ):
            raise AdapterOperationError(
                "cleanup_owned_container", "CLEANUP_FAILURE"
            )
        removed = self.executor.execute(
            logical_operation="container-cleanup",
            argv=(
                *self._docker_prefix(),
                "container",
                "rm",
                "--force",
                FUTURE_CONTAINER_NAME,
            ),
            process_environment=self._control_environment,
            expected_output_type="TEXT",
            timeout_seconds=60,
        )
        self._require_success(
            removed,
            "cleanup_owned_container",
            "CLEANUP_FAILURE",
        )
        record = {
            "record_type": "CLEANUP_RESULT",
            "record_state": "FINAL",
            "cleanup_status": "OWNED_CONTAINER_REMOVED",
            "container_removed": True,
            "container_id": container_id,
            "ownership_label": self.run_label,
            "command_record": removed.command_record_path,
            "result_record": removed.result_record_path,
            "created_at_utc": utc_now(),
        }
        self._write_record("run/cleanup.json", record)
        self._container_id = None
        return True

    def verify_zero_residue(self) -> bool:
        checks = (
            (
                "container",
                (
                    *self._docker_prefix(),
                    "container",
                    "ls",
                    "--all",
                    "--filter",
                    f"label={self.run_label}",
                    "--format",
                    "{{.ID}}",
                ),
            ),
            (
                "volume",
                (
                    *self._docker_prefix(),
                    "volume",
                    "ls",
                    "--filter",
                    f"label={self.run_label}",
                    "--format",
                    "{{.Name}}",
                ),
            ),
            (
                "network",
                (
                    *self._docker_prefix(),
                    "network",
                    "ls",
                    "--filter",
                    f"label={self.run_label}",
                    "--format",
                    "{{.ID}}",
                ),
            ),
        )
        retained: dict[str, str] = {}
        support: list[str] = []
        for resource_type, argv in checks:
            outcome = self.executor.execute(
                logical_operation=f"residue-{resource_type}",
                argv=argv,
                process_environment=self._control_environment,
                expected_output_type="TEXT",
            )
            self._require_success(
                outcome,
                "verify_zero_residue",
                "RESIDUE_DETECTED",
            )
            value = self._decode_retained(
                outcome.stdout_path, "verify_zero_residue"
            ).strip()
            retained[resource_type] = value
            support.extend((outcome.command_record_path, outcome.result_record_path))
        zero = all(not value for value in retained.values())
        record = {
            "record_type": "RESIDUE_VERIFICATION",
            "record_state": "FINAL",
            "zero_validation_residue": zero,
            "container_residue": bool(retained["container"]),
            "volume_residue": bool(retained["volume"]),
            "network_residue": bool(retained["network"]),
            "supporting_artifact_paths": support,
            "created_at_utc": utc_now(),
        }
        self._write_record("run/residue_verification.json", record)
        if not zero:
            raise AdapterOperationError(
                "verify_zero_residue", "RESIDUE_DETECTED"
            )
        return True


AdapterFactory = Callable[[FixedLiveConfiguration], LiveRuntimeAdapter]


def inspect_authorization(environ: Mapping[str, str]) -> AuthorizationRecord:
    """Classify the checkpoint without retaining, transforming, or returning it."""

    if AUTHORIZATION_VARIABLE not in environ:
        status = "ABSENT"
    elif environ.get(AUTHORIZATION_VARIABLE) == AUTHORIZATION_TOKEN:
        status = "PRESENT_MATCHED"
    else:
        status = "PRESENT_INCORRECT"
    return AuthorizationRecord(variable_name=AUTHORIZATION_VARIABLE, status=status)


def _case_step(case_id: str, suffix: str) -> str:
    if case_id not in PENDING_CASE_IDS:
        raise LiveOrchestrationBlocked(
            "12_case_boundary", "CORPUS_INTEGRITY_FAILURE"
        )
    return f"12.{case_id}.{suffix}"


def _invoke(
    step: str,
    classification: str,
    callback: Callable[..., Any],
    *args: object,
) -> Any:
    try:
        return callback(*args)
    except LiveOrchestrationBlocked:
        raise
    except AdapterOperationError as exc:
        raise LiveOrchestrationBlocked(
            step,
            exc.classification,
            _exception_type_name(exc),
        ) from exc
    except Exception as exc:
        raise LiveOrchestrationBlocked(
            step,
            classification,
            _exception_type_name(exc),
        ) from exc


def _require_true(value: object, step: str, classification: str) -> None:
    if value is not True:
        raise LiveOrchestrationBlocked(step, classification)


def _require_sqlcmd_shape(record: Mapping[str, Any], step: str) -> None:
    if record.get("executable_path") != FUTURE_SQLCMD_PATH:
        raise LiveOrchestrationBlocked(step, "SQLCMD_IDENTITY_FAILURE")
    if record.get("variant") != "ODBC":
        raise LiveOrchestrationBlocked(step, "SQLCMD_IDENTITY_FAILURE")
    supported = record.get("supported_options")
    if not isinstance(supported, Mapping) or not all(
        supported.get(name) is True for name in SQLCMD_RELEVANT_OPTIONS
    ):
        raise LiveOrchestrationBlocked(step, "SQLCMD_IDENTITY_FAILURE")


def _run_one_case(
    adapter: LiveRuntimeAdapter,
    case_id: str,
    steps: list[str],
) -> tuple[Mapping[str, Any], CaseOutcome]:
    if case_id not in PENDING_CASE_IDS:
        raise LiveOrchestrationBlocked(
            "12_case_boundary", "CORPUS_INTEGRITY_FAILURE"
        )

    step = _case_step(case_id, CASE_SUCCESS_SEQUENCE[0])
    _require_true(
        _invoke(step, "DATABASE_RESET_FAILURE", adapter.recreate_reset_case_state, case_id),
        step,
        "DATABASE_RESET_FAILURE",
    )
    steps.append(step)

    step = _case_step(case_id, CASE_SUCCESS_SEQUENCE[1])
    _require_true(
        _invoke(step, "INFRASTRUCTURE_FAILURE", adapter.install_shared_schema, case_id),
        step,
        "INFRASTRUCTURE_FAILURE",
    )
    steps.append(step)

    step = _case_step(case_id, CASE_SUCCESS_SEQUENCE[2])
    _require_true(
        _invoke(step, "INFRASTRUCTURE_FAILURE", adapter.install_committed_seed, case_id),
        step,
        "INFRASTRUCTURE_FAILURE",
    )
    steps.append(step)

    step = _case_step(case_id, CASE_SUCCESS_SEQUENCE[3])
    preconditions_matched = _invoke(
        step,
        "PRECONDITION_MISMATCH",
        adapter.run_every_precondition,
        case_id,
    )
    steps.append(step)

    step = _case_step(case_id, CASE_SUCCESS_SEQUENCE[4])
    _require_true(preconditions_matched, step, "PRECONDITION_MISMATCH")
    steps.append(step)

    step = _case_step(case_id, CASE_SUCCESS_SEQUENCE[5])
    _require_true(
        _invoke(step, "EVIDENCE_INCOMPLETE", adapter.capture_pre_state, case_id),
        step,
        "EVIDENCE_INCOMPLETE",
    )
    steps.append(step)

    step = _case_step(case_id, CASE_SUCCESS_SEQUENCE[6])
    _require_true(
        _invoke(
            step,
            "EVIDENCE_INCOMPLETE",
            adapter.validate_retained_preexecution_evidence,
            case_id,
        ),
        step,
        "EVIDENCE_INCOMPLETE",
    )
    _require_true(
        _invoke(
            step,
            "QUERY_HASH_MISMATCH",
            adapter.verify_submitted_query_hash,
            case_id,
        ),
        step,
        "QUERY_HASH_MISMATCH",
    )
    steps.append(step)

    step = _case_step(case_id, CASE_SUCCESS_SEQUENCE[7])
    _require_true(
        _invoke(
            step,
            "INFRASTRUCTURE_FAILURE",
            adapter.execute_submitted_script,
            case_id,
            1,
        ),
        step,
        "INFRASTRUCTURE_FAILURE",
    )
    steps.append(step)

    step = _case_step(case_id, CASE_SUCCESS_SEQUENCE[8])
    _require_true(
        _invoke(step, "EVIDENCE_INCOMPLETE", adapter.capture_first_post_state, case_id),
        step,
        "EVIDENCE_INCOMPLETE",
    )
    steps.append(step)

    step = _case_step(case_id, CASE_SUCCESS_SEQUENCE[9])
    _require_true(
        _invoke(step, "EVIDENCE_INCOMPLETE", adapter.run_first_postconditions, case_id),
        step,
        "EVIDENCE_INCOMPLETE",
    )
    steps.append(step)

    step = _case_step(case_id, CASE_SUCCESS_SEQUENCE[10])
    _require_true(
        _invoke(step, "EVIDENCE_INCOMPLETE", adapter.produce_first_state_diff, case_id),
        step,
        "EVIDENCE_INCOMPLETE",
    )
    steps.append(step)

    step = _case_step(case_id, CASE_SUCCESS_SEQUENCE[11])
    _require_true(
        _invoke(
            step,
            "INFRASTRUCTURE_FAILURE",
            adapter.execute_submitted_script,
            case_id,
            2,
        ),
        step,
        "INFRASTRUCTURE_FAILURE",
    )
    steps.append(step)

    step = _case_step(case_id, CASE_SUCCESS_SEQUENCE[12])
    _require_true(
        _invoke(
            step,
            "EVIDENCE_INCOMPLETE",
            adapter.capture_second_state,
            case_id,
        ),
        step,
        "EVIDENCE_INCOMPLETE",
    )
    _require_true(
        _invoke(
            step,
            "EVIDENCE_INCOMPLETE",
            adapter.run_second_postconditions,
            case_id,
        ),
        step,
        "EVIDENCE_INCOMPLETE",
    )
    _require_true(
        _invoke(
            step,
            "EVIDENCE_INCOMPLETE",
            adapter.produce_second_state_diff,
            case_id,
        ),
        step,
        "EVIDENCE_INCOMPLETE",
    )
    steps.append(step)

    step = _case_step(case_id, CASE_SUCCESS_SEQUENCE[13])
    _require_true(
        _invoke(step, "EVIDENCE_INCOMPLETE", adapter.calculate_idempotency, case_id),
        step,
        "EVIDENCE_INCOMPLETE",
    )
    steps.append(step)

    step = _case_step(case_id, CASE_SUCCESS_SEQUENCE[14])
    record = _invoke(
        step,
        "EVIDENCE_INCOMPLETE",
        adapter.create_case_runtime_validation_record,
        case_id,
    )
    if not isinstance(record, Mapping):
        raise LiveOrchestrationBlocked(step, "EVIDENCE_INCOMPLETE")
    if record.get("case_id") != case_id:
        raise LiveOrchestrationBlocked(step, "CORPUS_INTEGRITY_FAILURE")
    classification = record.get("runtime_classification")
    if classification not in CASE_RUNTIME_CLASSIFICATIONS:
        raise LiveOrchestrationBlocked(step, "EVIDENCE_INCOMPLETE")
    steps.append(step)

    step = _case_step(case_id, CASE_SUCCESS_SEQUENCE[15])
    _require_true(
        _invoke(
            step,
            "EVIDENCE_INCOMPLETE",
            adapter.validate_case_runtime_record,
            case_id,
            record,
        ),
        step,
        "EVIDENCE_INCOMPLETE",
    )
    if classification == "BLOCKED_BY_INFRASTRUCTURE":
        raise LiveOrchestrationBlocked(step, "CASE_RUNTIME_BLOCKED")
    steps.append(step)

    step = _case_step(case_id, CASE_SUCCESS_SEQUENCE[16])
    _require_true(
        _invoke(
            step,
            "DATABASE_RESET_FAILURE",
            adapter.drop_recreate_before_next_case,
            case_id,
        ),
        step,
        "DATABASE_RESET_FAILURE",
    )
    steps.append(step)

    return record, CaseOutcome(case_id, str(classification))


def run_live_orchestration(
    adapter_factory: AdapterFactory,
    *,
    environ: Mapping[str, str] | None = None,
) -> LiveRunReport:
    """Run the fixed high-level sequence with a separately supplied adapter.

    The authorization check is deliberately completed before ``adapter_factory``
    is called.  Tests inject a fake adapter; the R4C CLI injects the concrete,
    fixed-scope adapter.  No configuration is accepted from either the CLI or
    environment.
    """

    authorization = inspect_authorization(os.environ if environ is None else environ)
    if authorization.status != "PRESENT_MATCHED":
        return LiveRunReport(
            authorization=authorization,
            status="BLOCKED",
            failure_classification="AUTHORIZATION_REQUIRED",
            blocked_step="authorization_checkpoint",
            steps=(),
            cases=(),
            cleanup_status="NOT_REQUIRED",
            residue_status="NOT_CHECKED",
            adapter_constructed=False,
        )

    try:
        adapter = adapter_factory(FIXED_LIVE_CONFIGURATION)
    except Exception as exc:
        diagnostic = _failure_diagnostic(
            "adapter_construction",
            _exception_type_name(exc),
            _exception_message(exc),
        )
        return LiveRunReport(
            authorization=authorization,
            status="BLOCKED",
            failure_classification="UNEXPECTED_FAILURE",
            blocked_step="adapter_construction",
            steps=(),
            cases=(),
            cleanup_status="NOT_REQUIRED",
            residue_status="NOT_CHECKED",
            adapter_constructed=False,
            failure_diagnostic=diagnostic,
        )

    steps: list[str] = []
    records: list[Mapping[str, Any]] = []
    outcomes: list[CaseOutcome] = []
    start_attempted = False
    status = "PASS"
    failure_classification: str | None = None
    blocked_step: str | None = None
    cleanup_status = "NOT_REQUIRED"
    residue_status = "NOT_CHECKED"
    failure_diagnostic: SafeFailureDiagnostic | None = None
    active_gate = GLOBAL_SUCCESS_SEQUENCE[0]

    try:
        step = GLOBAL_SUCCESS_SEQUENCE[0]
        active_gate = step
        _require_true(
            _invoke(
                step,
                "CORPUS_INTEGRITY_FAILURE",
                adapter.verify_repository_and_corpus_hashes,
            ),
            step,
            "CORPUS_INTEGRITY_FAILURE",
        )
        steps.append(step)

        step = GLOBAL_SUCCESS_SEQUENCE[1]
        active_gate = step
        _require_true(
            _invoke(step, "INFRASTRUCTURE_FAILURE", adapter.verify_docker_context),
            step,
            "INFRASTRUCTURE_FAILURE",
        )
        steps.append(step)

        step = GLOBAL_SUCCESS_SEQUENCE[2]
        active_gate = step
        _require_true(
            _invoke(
                step,
                "INFRASTRUCTURE_FAILURE",
                adapter.verify_pinned_image_digest,
            ),
            step,
            "INFRASTRUCTURE_FAILURE",
        )
        steps.append(step)

        step = GLOBAL_SUCCESS_SEQUENCE[3]
        active_gate = step
        _require_true(
            _invoke(
                step,
                "ISOLATION_FAILURE",
                adapter.verify_no_conflicting_container,
            ),
            step,
            "ISOLATION_FAILURE",
        )
        steps.append(step)

        step = GLOBAL_SUCCESS_SEQUENCE[4]
        active_gate = step
        start_attempted = True
        _require_true(
            _invoke(
                step,
                "ISOLATION_FAILURE",
                adapter.start_one_isolated_container,
            ),
            step,
            "ISOLATION_FAILURE",
        )
        steps.append(step)

        step = GLOBAL_SUCCESS_SEQUENCE[5]
        active_gate = step
        _require_true(
            _invoke(step, "INFRASTRUCTURE_FAILURE", adapter.wait_for_readiness),
            step,
            "INFRASTRUCTURE_FAILURE",
        )
        steps.append(step)

        step = GLOBAL_SUCCESS_SEQUENCE[6]
        active_gate = step
        _require_true(
            _invoke(step, "ISOLATION_FAILURE", adapter.record_isolation_metadata),
            step,
            "ISOLATION_FAILURE",
        )
        steps.append(step)

        step = GLOBAL_SUCCESS_SEQUENCE[7]
        active_gate = step
        _require_true(
            _invoke(
                step,
                "SQLCMD_IDENTITY_FAILURE",
                adapter.verify_sqlcmd_executable,
            ),
            step,
            "SQLCMD_IDENTITY_FAILURE",
        )
        identity_record = _invoke(
            step,
            "SQLCMD_IDENTITY_FAILURE",
            adapter.capture_sqlcmd_identity,
        )
        if not isinstance(identity_record, Mapping):
            raise LiveOrchestrationBlocked(step, "SQLCMD_IDENTITY_FAILURE")
        _require_sqlcmd_shape(identity_record, step)
        steps.append(step)

        step = GLOBAL_SUCCESS_SEQUENCE[8]
        active_gate = step
        _invoke(
            step,
            "SQLCMD_IDENTITY_FAILURE",
            require_sqlcmd_identity_ready,
            identity_record,
        )
        steps.append(step)

        step = GLOBAL_SUCCESS_SEQUENCE[9]
        active_gate = step
        _require_true(
            _invoke(step, "AUTHENTICATION_FAILURE", adapter.authenticate),
            step,
            "AUTHENTICATION_FAILURE",
        )
        steps.append(step)

        step = GLOBAL_SUCCESS_SEQUENCE[10]
        active_gate = step
        _require_true(
            _invoke(
                step,
                "DATABASE_RESET_FAILURE",
                adapter.recreate_fixed_synthetic_database,
            ),
            step,
            "DATABASE_RESET_FAILURE",
        )
        steps.append(step)

        active_gate = GLOBAL_SUCCESS_SEQUENCE[11]
        steps.append(active_gate)
        for case_id in PENDING_CASE_IDS:
            record, outcome = _run_one_case(adapter, case_id, steps)
            records.append(record)
            outcomes.append(outcome)

        step = GLOBAL_SUCCESS_SEQUENCE[12]
        active_gate = step
        _require_true(
            _invoke(
                step,
                "EVIDENCE_INCOMPLETE",
                adapter.validate_all_runtime_evidence,
                tuple(records),
            ),
            step,
            "EVIDENCE_INCOMPLETE",
        )
        steps.append(step)

        if all(outcome.runtime_classification == "MATCHED" for outcome in outcomes):
            step = GLOBAL_SUCCESS_SEQUENCE[13]
            active_gate = step
            _require_true(
                _invoke(
                    step,
                    "EVIDENCE_INCOMPLETE",
                    adapter.update_permitted_execution_validation_metadata,
                    tuple(records),
                ),
                step,
                "EVIDENCE_INCOMPLETE",
            )
            steps.append(step)
        else:
            steps.append("14_metadata_update_skipped_nonmatched")
            status = "MISMATCHED"
    except LiveOrchestrationBlocked as exc:
        failure_diagnostic = _blocked_failure_diagnostic(exc, adapter)
        status = "BLOCKED"
        failure_classification = exc.classification
        blocked_step = exc.step
    except Exception as exc:  # defensive containment for adapter bugs
        failure_diagnostic = _adapter_failure_diagnostic(
            active_gate, exc, adapter
        )
        status = "BLOCKED"
        failure_classification = "UNEXPECTED_FAILURE"
        blocked_step = active_gate
    finally:
        if start_attempted:
            cleanup_step = GLOBAL_SUCCESS_SEQUENCE[14]
            try:
                cleanup_ok = _invoke(
                    cleanup_step,
                    "CLEANUP_FAILURE",
                    adapter.cleanup_owned_container,
                )
                _require_true(cleanup_ok, cleanup_step, "CLEANUP_FAILURE")
                cleanup_status = "PASS"
                steps.append(cleanup_step)
            except LiveOrchestrationBlocked as exc:
                cleanup_status = "FAILED"
                status = "BLOCKED"
                if failure_classification is None:
                    failure_diagnostic = _blocked_failure_diagnostic(exc, adapter)
                    failure_classification = exc.classification
                    blocked_step = exc.step

            residue_step = GLOBAL_SUCCESS_SEQUENCE[15]
            try:
                residue_ok = _invoke(
                    residue_step,
                    "RESIDUE_DETECTED",
                    adapter.verify_zero_residue,
                )
                _require_true(residue_ok, residue_step, "RESIDUE_DETECTED")
                residue_status = "PASS"
                steps.append(residue_step)
            except LiveOrchestrationBlocked as exc:
                residue_status = "FAILED"
                status = "BLOCKED"
                if failure_classification is None:
                    failure_diagnostic = _blocked_failure_diagnostic(exc, adapter)
                    failure_classification = exc.classification
                    blocked_step = exc.step

    return LiveRunReport(
        authorization=authorization,
        status=status,
        failure_classification=failure_classification,
        blocked_step=blocked_step,
        steps=tuple(steps),
        cases=tuple(outcomes),
        cleanup_status=cleanup_status,
        residue_status=residue_status,
        adapter_constructed=True,
        failure_diagnostic=failure_diagnostic,
    )


def main(argv: Sequence[str] | None = None) -> int:
    """No-argument entry point for the exact authorization-gated R4D run."""

    arguments = tuple(sys.argv[1:] if argv is None else argv)
    if arguments:
        report = {
            "status": "BLOCKED",
            "failure_classification": "UNEXPECTED_ARGUMENT",
            "adapter_constructed": False,
        }
        print(json.dumps(report, sort_keys=True))
        return 2

    report = run_live_orchestration(
        ConcreteProductionAdapter,
        environ=os.environ,
    )
    print(json.dumps(report.as_dict(), sort_keys=True))
    return 0 if report.status == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
