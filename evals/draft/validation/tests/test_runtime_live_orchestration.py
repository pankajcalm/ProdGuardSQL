"""Offline fake-only tests for the R4D live-orchestration sequence.

These tests never spawn a process and never invoke Docker, sqlcmd, SQL Server,
LocalDB, or an API.  Successful orchestration behavior comes from an in-memory
semantic fake; concrete-adapter tests inspect only pure fixed command builders.
"""

from __future__ import annotations

from contextlib import redirect_stdout
import importlib.util
import io
from pathlib import Path
import subprocess
import sys
import tempfile
from typing import Callable
import unittest
from unittest import mock


VALIDATION_ROOT = Path(__file__).resolve().parents[1]
LIVE_PATH = VALIDATION_ROOT / "validate_runtime_live.py"

if str(VALIDATION_ROOT) not in sys.path:
    sys.path.insert(0, str(VALIDATION_ROOT))

_MODULE_SPEC = importlib.util.spec_from_file_location(
    "prodguard_runtime_live_orchestration_under_test", LIVE_PATH
)
if _MODULE_SPEC is None or _MODULE_SPEC.loader is None:  # pragma: no cover
    raise RuntimeError("Unable to load validate_runtime_live.py")
live = importlib.util.module_from_spec(_MODULE_SPEC)
sys.modules[_MODULE_SPEC.name] = live
_MODULE_SPEC.loader.exec_module(live)


def live_identity_record(
    *,
    variant: str = "ODBC",
    unsupported_option: str | None = None,
) -> dict[str, object]:
    options = {name: True for name in live.SQLCMD_RELEVANT_OPTIONS}
    if unsupported_option is not None:
        options[unsupported_option] = False
    command_id = "cmd-000001-" + ("a" * 32)
    return {
        "schema_version": "1.1",
        "artifact_type": "SQLCMD_IDENTITY",
        "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
        "live_probe_observation": True,
        "probe_status": "OBSERVED",
        "executable_path": live.FUTURE_SQLCMD_PATH,
        "variant": variant,
        "probe_command_id": command_id,
        "probe_output_path": f"commands/{command_id}/stdout.txt",
        "probe_output_sha256": "b" * 64,
        "version_evidence_source": "COMPLETE_HELP_OUTPUT",
        "supported_options": options,
        "password_argument_used": False,
        "trim_and_variable_width_combined": False,
        "captured_at": "2026-08-30T12:00:00Z",
    }


class FakeLiveAdapter:
    """Stateful semantic fake; it has no process-launch capability."""

    def __init__(
        self,
        configuration: live.FixedLiveConfiguration,
        *,
        fail_at: str | None = None,
        identity_variant: str = "ODBC",
        unsupported_option: str | None = None,
        case_classifications: dict[str, str] | None = None,
        shared_order: list[str] | None = None,
    ) -> None:
        self.configuration = configuration
        self.fail_at = fail_at
        self.identity_variant = identity_variant
        self.unsupported_option = unsupported_option
        self.case_classifications = case_classifications or {}
        self.events: list[str] = []
        self.shared_order = shared_order
        self.submitted_callback_count = 0
        self.metadata_update_count = 0
        self.cleanup_count = 0
        self.residue_check_count = 0

    def _event(self, event: str) -> bool:
        self.events.append(event)
        if self.shared_order is not None:
            self.shared_order.append(event)
        if self.fail_at == event:
            return False
        return True

    def verify_repository_and_corpus_hashes(self) -> bool:
        return self._event("repository_corpus_hashes")

    def verify_docker_context(self) -> bool:
        return self._event("docker_context")

    def verify_pinned_image_digest(self) -> bool:
        return self._event("image_digest")

    def verify_no_conflicting_container(self) -> bool:
        return self._event("no_conflicting_container")

    def start_one_isolated_container(self) -> bool:
        return self._event("start_container")

    def wait_for_readiness(self) -> bool:
        return self._event("readiness")

    def record_isolation_metadata(self) -> bool:
        return self._event("isolation_metadata")

    def verify_sqlcmd_executable(self) -> bool:
        return self._event("sqlcmd_executable")

    def capture_sqlcmd_identity(self) -> dict[str, object]:
        self._event("sqlcmd_identity")
        return live_identity_record(
            variant=self.identity_variant,
            unsupported_option=self.unsupported_option,
        )

    def authenticate(self) -> bool:
        return self._event("authenticate")

    def recreate_fixed_synthetic_database(self) -> bool:
        return self._event("recreate_database")

    def recreate_reset_case_state(self, case_id: str) -> bool:
        return self._event(f"reset:{case_id}")

    def install_shared_schema(self, case_id: str) -> bool:
        return self._event(f"schema:{case_id}")

    def install_committed_seed(self, case_id: str) -> bool:
        return self._event(f"seed:{case_id}")

    def run_every_precondition(self, case_id: str) -> bool:
        return self._event(f"preconditions:{case_id}")

    def capture_pre_state(self, case_id: str) -> bool:
        return self._event(f"pre_state:{case_id}")

    def validate_retained_preexecution_evidence(self, case_id: str) -> bool:
        return self._event(f"retained_evidence:{case_id}")

    def verify_submitted_query_hash(self, case_id: str) -> bool:
        return self._event(f"query_hash:{case_id}")

    def execute_submitted_script(self, case_id: str, run_number: int) -> bool:
        self.submitted_callback_count += 1
        return self._event(f"submitted:{run_number}:{case_id}")

    def capture_first_post_state(self, case_id: str) -> bool:
        return self._event(f"first_post_state:{case_id}")

    def run_first_postconditions(self, case_id: str) -> bool:
        return self._event(f"first_postconditions:{case_id}")

    def produce_first_state_diff(self, case_id: str) -> bool:
        return self._event(f"first_state_diff:{case_id}")

    def capture_second_state(self, case_id: str) -> bool:
        return self._event(f"second_state:{case_id}")

    def run_second_postconditions(self, case_id: str) -> bool:
        return self._event(f"second_postconditions:{case_id}")

    def produce_second_state_diff(self, case_id: str) -> bool:
        return self._event(f"second_state_diff:{case_id}")

    def calculate_idempotency(self, case_id: str) -> bool:
        return self._event(f"idempotency:{case_id}")

    def create_case_runtime_validation_record(
        self, case_id: str
    ) -> dict[str, object]:
        self._event(f"create_record:{case_id}")
        return {
            "case_id": case_id,
            "runtime_classification": self.case_classifications.get(
                case_id, "MATCHED"
            ),
        }

    def validate_case_runtime_record(
        self, case_id: str, record: dict[str, object]
    ) -> bool:
        if record.get("case_id") != case_id:
            raise AssertionError("fake received a cross-case record")
        return self._event(f"validate_record:{case_id}")

    def drop_recreate_before_next_case(self, case_id: str) -> bool:
        return self._event(f"reset_after:{case_id}")

    def validate_all_runtime_evidence(
        self, records: tuple[dict[str, object], ...]
    ) -> bool:
        if tuple(record["case_id"] for record in records) != live.PENDING_CASE_IDS:
            raise AssertionError("fake received incomplete or reordered evidence")
        return self._event("validate_all_evidence")

    def update_permitted_execution_validation_metadata(
        self, records: tuple[dict[str, object], ...]
    ) -> bool:
        if tuple(record["case_id"] for record in records) != live.PENDING_CASE_IDS:
            raise AssertionError("fake received incomplete metadata input")
        self.metadata_update_count += 1
        return self._event("update_metadata")

    def cleanup_owned_container(self) -> bool:
        self.cleanup_count += 1
        return self._event("cleanup")

    def verify_zero_residue(self) -> bool:
        self.residue_check_count += 1
        return self._event("zero_residue")


class LiveOrchestrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.no_process = mock.patch.object(
            subprocess,
            "Popen",
            side_effect=AssertionError("a test attempted to spawn a process"),
        )
        self.no_run = mock.patch.object(
            subprocess,
            "run",
            side_effect=AssertionError("a test attempted to spawn a process"),
        )
        self.no_process.start()
        self.no_run.start()
        self.addCleanup(self.no_process.stop)
        self.addCleanup(self.no_run.stop)

    @staticmethod
    def _process(
        exit_code: int,
        *,
        stdout: bytes = b"",
        stderr: bytes = b"",
    ) -> mock.Mock:
        process = mock.Mock()
        process.stdout = io.BytesIO(stdout)
        process.stderr = io.BytesIO(stderr)
        process.wait.return_value = exit_code
        return process

    def _exercise_readiness(
        self,
        process_effects: list[object],
        *,
        launch_observer: Callable[[Path], None] | None = None,
    ) -> tuple[
        live.ConcreteProductionAdapter,
        Path,
        bool | None,
        live.AdapterOperationError | None,
        mock.Mock,
    ]:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        evidence_root = Path(temporary.name) / "evidence"
        evidence_root.mkdir()
        adapter = object.__new__(live.ConcreteProductionAdapter)
        adapter.evidence_root = evidence_root
        adapter.store = live.AtomicJsonStore()
        adapter._control_environment = {
            "PATH": "<TEST_PATH>",
            "SYSTEMROOT": "<TEST_SYSTEMROOT>",
            "USERPROFILE": "<TEST_USERPROFILE>",
        }
        adapter.executor = live.FixedDockerCommandExecutor(
            evidence_root,
            "S" * live.LIVE_SQL_CREDENTIAL_MINIMUM_LENGTH,
        )
        result: bool | None = None
        failure: live.AdapterOperationError | None = None
        effects = iter(process_effects)

        def launch(*_args: object, **_kwargs: object) -> object:
            if launch_observer is not None:
                launch_observer(evidence_root)
            effect = next(effects)
            if isinstance(effect, BaseException):
                raise effect
            return effect

        launcher = mock.Mock(side_effect=launch)
        with mock.patch.object(live.subprocess, "Popen", launcher):
            with mock.patch.object(live.time, "sleep"):
                try:
                    result = adapter.wait_for_readiness()
                except live.AdapterOperationError as exc:
                    failure = exc
        return adapter, evidence_root, result, failure, launcher

    @staticmethod
    def _run_fake(
        *,
        fail_at: str | None = None,
        identity_variant: str = "ODBC",
        unsupported_option: str | None = None,
        case_classifications: dict[str, str] | None = None,
        shared_order: list[str] | None = None,
    ) -> tuple[live.LiveRunReport, FakeLiveAdapter]:
        holder: dict[str, FakeLiveAdapter] = {}

        def factory(
            configuration: live.FixedLiveConfiguration,
        ) -> FakeLiveAdapter:
            adapter = FakeLiveAdapter(
                configuration,
                fail_at=fail_at,
                identity_variant=identity_variant,
                unsupported_option=unsupported_option,
                case_classifications=case_classifications,
                shared_order=shared_order,
            )
            holder["adapter"] = adapter
            return adapter

        report = live.run_live_orchestration(
            factory,
            environ={live.AUTHORIZATION_VARIABLE: live.AUTHORIZATION_TOKEN},
        )
        return report, holder["adapter"]

    def test_authorization_gate_precedes_adapter_construction(self) -> None:
        for environment, expected_status in (
            ({}, "ABSENT"),
            ({live.AUTHORIZATION_VARIABLE: "incorrect-checkpoint"}, "PRESENT_INCORRECT"),
        ):
            with self.subTest(status=expected_status):
                calls = 0

                def forbidden_factory(
                    configuration: live.FixedLiveConfiguration,
                ) -> FakeLiveAdapter:
                    nonlocal calls
                    calls += 1
                    return FakeLiveAdapter(configuration)

                report = live.run_live_orchestration(
                    forbidden_factory,
                    environ=environment,
                )
                self.assertEqual(0, calls)
                self.assertFalse(report.adapter_constructed)
                self.assertEqual("BLOCKED", report.status)
                self.assertEqual(expected_status, report.authorization.status)
                serialized = str(report.as_dict())
                self.assertNotIn("incorrect-checkpoint", serialized)
                self.assertNotIn(live.AUTHORIZATION_TOKEN, serialized)
                self.assertFalse(report.authorization.is_security_credential)
                self.assertFalse(report.authorization.identity_verified)
                self.assertIsNone(report.failure_diagnostic)

    def test_adapter_factory_exception_retains_safe_fail_closed_diagnostic(self) -> None:
        credential = "sk-proj-" + ("A" * 24)

        def failing_factory(
            _configuration: live.FixedLiveConfiguration,
        ) -> FakeLiveAdapter:
            raise PermissionError(f"factory denied for {credential}")

        report = live.run_live_orchestration(
            failing_factory,
            environ={live.AUTHORIZATION_VARIABLE: live.AUTHORIZATION_TOKEN},
        )
        self.assertEqual("BLOCKED", report.status)
        self.assertEqual("UNEXPECTED_FAILURE", report.failure_classification)
        self.assertEqual("adapter_construction", report.blocked_step)
        self.assertFalse(report.adapter_constructed)
        diagnostic = report.failure_diagnostic
        self.assertIsNotNone(diagnostic)
        self.assertEqual("adapter_construction", diagnostic.originating_gate)
        self.assertEqual("PermissionError", diagnostic.exception_type)
        self.assertIn("factory denied", diagnostic.sanitized_message)
        self.assertIn("<REDACTED_CREDENTIAL>", diagnostic.sanitized_message)
        self.assertNotIn(credential, str(report.as_dict()))

    def test_defensive_outer_exception_retains_gate_and_redacts_exact_secret(self) -> None:
        credential = "UnitSecret" + ("B" * 32)
        holder: dict[str, FakeLiveAdapter] = {}

        class DiagnosticAdapter(FakeLiveAdapter):
            def sanitize_failure_message(self, message: str) -> str:
                return live.SecretRedactor((credential,)).redact_text(message)

        def factory(
            configuration: live.FixedLiveConfiguration,
        ) -> DiagnosticAdapter:
            adapter = DiagnosticAdapter(configuration)
            holder["adapter"] = adapter
            return adapter

        with mock.patch.object(
            live,
            "_run_one_case",
            side_effect=RuntimeError(f"case-loop defect exposed {credential}"),
        ):
            report = live.run_live_orchestration(
                factory,
                environ={live.AUTHORIZATION_VARIABLE: live.AUTHORIZATION_TOKEN},
            )
        diagnostic = report.failure_diagnostic
        self.assertEqual("BLOCKED", report.status)
        self.assertEqual("UNEXPECTED_FAILURE", report.failure_classification)
        self.assertEqual("12_execute_exact_pending_cases", report.blocked_step)
        self.assertEqual("12_execute_exact_pending_cases", diagnostic.originating_gate)
        self.assertEqual("RuntimeError", diagnostic.exception_type)
        self.assertIn("case-loop defect exposed", diagnostic.sanitized_message)
        self.assertNotIn(credential, str(report.as_dict()))
        self.assertEqual(1, holder["adapter"].cleanup_count)
        self.assertEqual(1, holder["adapter"].residue_check_count)

    def test_wrapped_adapter_callback_exception_uses_exact_value_redactor(self) -> None:
        credential = "UnitSecret" + ("C" * 32)

        class CallbackFailureAdapter(FakeLiveAdapter):
            def verify_repository_and_corpus_hashes(self) -> bool:
                raise RuntimeError(f"callback retained {credential}")

            def sanitize_failure_message(self, message: str) -> str:
                return live.SecretRedactor((credential,)).redact_text(message)

        report = live.run_live_orchestration(
            CallbackFailureAdapter,
            environ={live.AUTHORIZATION_VARIABLE: live.AUTHORIZATION_TOKEN},
        )
        self.assertEqual("BLOCKED", report.status)
        self.assertEqual("CORPUS_INTEGRITY_FAILURE", report.failure_classification)
        self.assertEqual("01_verify_repository_and_corpus_hashes", report.blocked_step)
        self.assertEqual("RuntimeError", report.failure_diagnostic.exception_type)
        self.assertIn("callback retained", report.failure_diagnostic.sanitized_message)
        self.assertNotIn(credential, str(report.as_dict()))
        self.assertIn(
            "<REDACTED_CREDENTIAL>",
            report.failure_diagnostic.sanitized_message,
        )

    def test_outer_diagnostic_sanitizer_failure_uses_fixed_safe_fallback(self) -> None:
        class FailingSanitizerAdapter(FakeLiveAdapter):
            def sanitize_failure_message(self, _message: str) -> str:
                raise RuntimeError("sanitizer unavailable")

        def factory(
            configuration: live.FixedLiveConfiguration,
        ) -> FailingSanitizerAdapter:
            return FailingSanitizerAdapter(configuration)

        with mock.patch.object(
            live,
            "_run_one_case",
            side_effect=RuntimeError("unsafe detail"),
        ):
            report = live.run_live_orchestration(
                factory,
                environ={live.AUTHORIZATION_VARIABLE: live.AUTHORIZATION_TOKEN},
            )
        self.assertEqual("BLOCKED", report.status)
        self.assertEqual("UNEXPECTED_FAILURE", report.failure_classification)
        self.assertEqual(
            live._DIAGNOSTIC_SANITIZATION_FAILED,
            report.failure_diagnostic.sanitized_message,
        )

    def test_outer_diagnostic_sanitizer_lookup_failure_stays_fail_closed(self) -> None:
        class FailingLookupAdapter(FakeLiveAdapter):
            @property
            def sanitize_failure_message(self) -> object:
                raise RuntimeError("sanitizer lookup unavailable")

        with mock.patch.object(
            live,
            "_run_one_case",
            side_effect=RuntimeError("unsafe detail"),
        ):
            report = live.run_live_orchestration(
                FailingLookupAdapter,
                environ={live.AUTHORIZATION_VARIABLE: live.AUTHORIZATION_TOKEN},
            )
        self.assertEqual("BLOCKED", report.status)
        self.assertEqual("UNEXPECTED_FAILURE", report.failure_classification)
        self.assertEqual(
            live._DIAGNOSTIC_SANITIZATION_FAILED,
            report.failure_diagnostic.sanitized_message,
        )

    def test_empty_outer_exception_message_uses_nonempty_fallback(self) -> None:
        def failing_factory(
            _configuration: live.FixedLiveConfiguration,
        ) -> FakeLiveAdapter:
            raise ValueError()

        report = live.run_live_orchestration(
            failing_factory,
            environ={live.AUTHORIZATION_VARIABLE: live.AUTHORIZATION_TOKEN},
        )
        self.assertEqual("ValueError", report.failure_diagnostic.exception_type)
        self.assertEqual(
            live._DIAGNOSTIC_MESSAGE_EMPTY,
            report.failure_diagnostic.sanitized_message,
        )

    def test_pathological_exception_type_and_string_remain_fail_closed(self) -> None:
        class BrokenDiagnosticError(Exception):
            def __str__(self) -> str:
                raise RuntimeError("string conversion failed")

        BrokenDiagnosticError.__name__ = "bad type name"

        def failing_factory(
            _configuration: live.FixedLiveConfiguration,
        ) -> FakeLiveAdapter:
            raise BrokenDiagnosticError()

        report = live.run_live_orchestration(
            failing_factory,
            environ={live.AUTHORIZATION_VARIABLE: live.AUTHORIZATION_TOKEN},
        )
        self.assertEqual("BLOCKED", report.status)
        self.assertEqual("UNEXPECTED_FAILURE", report.failure_classification)
        self.assertEqual("UnexpectedException", report.failure_diagnostic.exception_type)
        self.assertEqual(
            live._DIAGNOSTIC_SANITIZATION_FAILED,
            report.failure_diagnostic.sanitized_message,
        )

    def test_cli_rejects_every_argument_before_adapter_construction(self) -> None:
        factory = mock.Mock(side_effect=AssertionError("adapter constructed"))
        output = io.StringIO()
        with mock.patch.object(live, "ConcreteProductionAdapter", factory):
            with redirect_stdout(output):
                exit_code = live.main(("--context", "anything"))
        self.assertEqual(2, exit_code)
        factory.assert_not_called()
        self.assertIn('"failure_classification": "UNEXPECTED_ARGUMENT"', output.getvalue())

    def test_configuration_and_concrete_command_scope_are_fixed(self) -> None:
        configuration = live.FIXED_LIVE_CONFIGURATION
        self.assertEqual(live.FUTURE_DOCKER_CONTEXT, configuration.docker_context)
        self.assertEqual(live.FUTURE_SQL_SERVER_IMAGE, configuration.image_reference)
        self.assertEqual(live.FUTURE_SQL_SERVER_IMAGE_DIGEST, configuration.image_digest)
        self.assertEqual(live.FUTURE_CONTAINER_NAME, configuration.container_name)
        self.assertEqual(live.FUTURE_DATABASE_NAME, configuration.database_name)
        self.assertEqual(live.FUTURE_SQLCMD_PATH, configuration.sqlcmd_path)
        self.assertEqual(live.PENDING_CASE_IDS, configuration.pending_case_ids)
        self.assertEqual("none", configuration.container_network)
        self.assertEqual((), configuration.published_ports)
        self.assertEqual((), configuration.mounted_volumes)
        self.assertNotIn("LocalDB", repr(configuration))
        with self.assertRaises(TypeError):
            live.FixedLiveConfiguration(docker_context="alternate")

        adapter = object.__new__(live.ConcreteProductionAdapter)
        adapter.run_id = "a" * 32
        adapter.run_label = "com.prodguard.run=" + adapter.run_id
        docker_run = adapter._docker_run_argv()
        self.assertEqual("docker", docker_run[0])
        self.assertEqual(("--context", live.FUTURE_DOCKER_CONTEXT), docker_run[1:3])
        self.assertIn(("--network", "none"), tuple(zip(docker_run, docker_run[1:])))
        self.assertNotIn("--publish", docker_run)
        self.assertNotIn("-p", docker_run)
        self.assertNotIn("--volume", docker_run)
        self.assertNotIn("-v", docker_run)
        self.assertEqual(live.FUTURE_SQL_SERVER_IMAGE, docker_run[-1])

        for database in (live.FUTURE_DATABASE_NAME, "master"):
            with self.subTest(database=database):
                commands = (
                    live.ConcreteProductionAdapter._sqlcmd_argv(
                        database=database,
                        query="SET NOCOUNT ON; SELECT 1;",
                    ),
                    live.ConcreteProductionAdapter._sqlcmd_argv(
                        database=database,
                        input_path="/prodguard/queries/snapshot.sql",
                    ),
                )
                for sqlcmd in commands:
                    with self.subTest(database=database, input_option=sqlcmd[-2]):
                        option_start = sqlcmd.index(live.FUTURE_SQLCMD_PATH) + 1
                        input_option = "-Q" if "-Q" in sqlcmd else "-i"
                        option_end = sqlcmd.index(input_option)
                        observed_options = sqlcmd[option_start:option_end]
                        shared_options = live.FutureCommandFactory.sqlcmd_options(database)
                        self.assertEqual(observed_options, shared_options)
                        if database == live.FUTURE_DATABASE_NAME:
                            self.assertEqual(
                                observed_options,
                                live.FutureCommandFactory.SQLCMD_SNAPSHOT_OPTIONS,
                            )
                        adjacent = tuple(zip(observed_options, observed_options[1:]))
                        self.assertIn(("-h", "-1"), adjacent)
                        self.assertNotIn("-y", observed_options)
                        self.assertFalse(
                            "-h" in observed_options and ("-y", "0") in adjacent
                        )
                        self.assertIn("tcp:127.0.0.1,1433", sqlcmd)
                        self.assertNotIn("-P", sqlcmd)
                        self.assertNotIn("LocalDB", " ".join(sqlcmd))
        with self.assertRaises(live.AdapterOperationError):
            live.ConcreteProductionAdapter._sqlcmd_argv(
                database="alternate",
                query="SELECT 1",
            )

    def test_low_level_executor_rejects_unpinned_and_credential_argv(self) -> None:
        live.FixedDockerCommandExecutor._validate_docker_argv(
            ("docker", "context", "show")
        )
        live.FixedDockerCommandExecutor._validate_docker_argv(
            (
                "docker",
                "--context",
                live.FUTURE_DOCKER_CONTEXT,
                "container",
                "ls",
            )
        )
        with self.assertRaises(live.AdapterOperationError):
            live.FixedDockerCommandExecutor._validate_docker_argv(
                ("docker", "container", "ls")
            )
        with self.assertRaises(live.AdapterOperationError):
            live.FixedDockerCommandExecutor._validate_docker_argv(
                (
                    "docker",
                    "--context",
                    live.FUTURE_DOCKER_CONTEXT,
                    "exec",
                    live.FUTURE_CONTAINER_NAME,
                    "sqlcmd",
                    "-Psecret",
                )
            )

    def test_live_result_records_hash_both_retained_streams(self) -> None:
        stdout = b"retained stdout\n"
        stderr = b"retained stderr\n"
        process = mock.Mock()
        process.stdout = io.BytesIO(stdout)
        process.stderr = io.BytesIO(stderr)
        process.wait.return_value = 0
        with tempfile.TemporaryDirectory() as temporary:
            evidence_root = Path(temporary) / "evidence"
            evidence_root.mkdir()
            executor = live.FixedDockerCommandExecutor(
                evidence_root,
                "S" * live.LIVE_SQL_CREDENTIAL_MINIMUM_LENGTH,
            )
            with mock.patch.object(live.subprocess, "Popen", return_value=process):
                outcome = executor.execute(
                    logical_operation="docker-context",
                    argv=("docker", "context", "show"),
                    process_environment={"PATH": "<TEST_PATH>"},
                    expected_output_type="TEXT",
                )
            self.assertEqual(live.sha256_bytes(stdout), outcome.result["stdout_sha256"])
            self.assertEqual(live.sha256_bytes(stderr), outcome.result["stderr_sha256"])
            process.communicate.assert_not_called()
            complete = live.AtomicJsonStore.load_complete(
                evidence_root / outcome.result_record_path
            )
            self.assertEqual(outcome.result["stdout_sha256"], complete["stdout_sha256"])
            self.assertEqual(outcome.result["stderr_sha256"], complete["stderr_sha256"])

    def test_readiness_missing_errorlog_is_clean_not_ready(self) -> None:
        _adapter, root, result, failure, launcher = self._exercise_readiness(
            [self._process(1), self._process(0)]
        )
        self.assertTrue(result)
        self.assertIsNone(failure)
        attempt = live.read_strict_json(
            root / "run/readiness/attempt-001.json"
        )
        self.assertEqual("NOT_READY", attempt["interpretation"])
        self.assertEqual(1, attempt["exit_code"])
        self.assertEqual(0, attempt["stderr_byte_count"])
        command = live.AtomicJsonStore.load_complete(
            root / str(attempt["command_record"])
        )
        script = str(command["sanitized_argv"][-1])
        self.assertIn("test -f /var/opt/mssql/log/errorlog &&", script)
        self.assertNotIn("while", script)
        self.assertEqual(2, launcher.call_count)

    def test_readiness_marker_absent_is_clean_not_ready(self) -> None:
        _adapter, root, result, failure, _launcher = self._exercise_readiness(
            [self._process(1), self._process(0)]
        )
        self.assertTrue(result)
        self.assertIsNone(failure)
        attempt = live.read_strict_json(
            root / "run/readiness/attempt-001.json"
        )
        self.assertEqual("PROCESS_EXIT_NONZERO", attempt["process_failure_classification"])
        self.assertEqual("NOT_READY", attempt["interpretation"])
        command = live.AtomicJsonStore.load_complete(
            root / str(attempt["command_record"])
        )
        self.assertIn(
            "grep -Fq 'SQL Server is now ready for client connections'",
            str(command["sanitized_argv"][-1]),
        )

    def test_readiness_exit_zero_empty_stderr_is_ready(self) -> None:
        _adapter, root, result, failure, launcher = self._exercise_readiness(
            [self._process(0)]
        )
        self.assertTrue(result)
        self.assertIsNone(failure)
        self.assertEqual(1, launcher.call_count)
        attempt = live.read_strict_json(
            root / "run/readiness/attempt-001.json"
        )
        self.assertEqual("READY", attempt["interpretation"])

    def test_readiness_exit_one_with_stdout_and_empty_stderr_is_not_ready(self) -> None:
        _adapter, root, result, failure, launcher = self._exercise_readiness(
            [self._process(1, stdout=b"retained poll output\n"), self._process(0)]
        )
        self.assertTrue(result)
        self.assertIsNone(failure)
        self.assertEqual(2, launcher.call_count)
        attempt = live.read_strict_json(
            root / "run/readiness/attempt-001.json"
        )
        self.assertEqual("NOT_READY", attempt["interpretation"])
        self.assertGreater(attempt["stdout_byte_count"], 0)
        self.assertEqual(0, attempt["stderr_byte_count"])

    def test_readiness_exit_zero_with_stdout_and_empty_stderr_is_ready(self) -> None:
        _adapter, root, result, failure, launcher = self._exercise_readiness(
            [self._process(0, stdout=b"retained poll output\n")]
        )
        self.assertTrue(result)
        self.assertIsNone(failure)
        self.assertEqual(1, launcher.call_count)
        attempt = live.read_strict_json(
            root / "run/readiness/attempt-001.json"
        )
        self.assertEqual("READY", attempt["interpretation"])
        self.assertGreater(attempt["stdout_byte_count"], 0)
        self.assertEqual(0, attempt["stderr_byte_count"])

    def test_readiness_exit_one_with_stderr_is_infrastructure_failure(self) -> None:
        _adapter, root, result, failure, launcher = self._exercise_readiness(
            [self._process(1, stderr=b"unexpected diagnostic\n")]
        )
        self.assertIsNone(result)
        self.assertIsNotNone(failure)
        self.assertEqual("INFRASTRUCTURE_FAILURE", failure.classification)
        self.assertEqual(1, launcher.call_count)
        attempt = live.read_strict_json(
            root / "run/readiness/attempt-001.json"
        )
        self.assertEqual("FAILURE", attempt["interpretation"])
        self.assertGreater(attempt["stderr_byte_count"], 0)

    def test_readiness_exit_zero_with_stderr_is_infrastructure_failure(self) -> None:
        _adapter, root, result, failure, launcher = self._exercise_readiness(
            [self._process(0, stderr=b"unexpected warning\n")]
        )
        self.assertIsNone(result)
        self.assertEqual("INFRASTRUCTURE_FAILURE", failure.classification)
        self.assertEqual(1, launcher.call_count)
        summary = live.read_strict_json(root / "run/readiness/result.json")
        self.assertEqual("FAILURE", summary["status"])

    def test_readiness_unexpected_exit_is_infrastructure_failure(self) -> None:
        _adapter, root, result, failure, launcher = self._exercise_readiness(
            [self._process(2)]
        )
        self.assertIsNone(result)
        self.assertEqual("INFRASTRUCTURE_FAILURE", failure.classification)
        self.assertEqual(1, launcher.call_count)
        attempt = live.read_strict_json(
            root / "run/readiness/attempt-001.json"
        )
        self.assertEqual("FAILURE", attempt["interpretation"])

    def test_readiness_timeout_retains_every_clean_not_ready_attempt(self) -> None:
        _adapter, root, result, failure, launcher = self._exercise_readiness(
            [
                self._process(1)
                for _ in range(live.FutureCommandFactory.READINESS_MAX_ATTEMPTS)
            ],
        )
        self.assertIsNone(result)
        self.assertEqual("READINESS_TIMEOUT", failure.classification)
        self.assertEqual(
            live.FutureCommandFactory.READINESS_MAX_ATTEMPTS,
            launcher.call_count,
        )
        summary = live.read_strict_json(root / "run/readiness/result.json")
        self.assertEqual("READINESS_TIMEOUT", summary["status"])
        self.assertEqual(
            live.FutureCommandFactory.READINESS_MAX_ATTEMPTS,
            summary["attempt_count"],
        )
        self.assertEqual(
            live.FutureCommandFactory.READINESS_MAX_ATTEMPTS,
            len(summary["attempt_record_paths"]),
        )
        for relative in summary["attempt_record_paths"]:
            self.assertTrue((root / relative).is_file())
        live.validate_readiness_evidence_bundle(summary, root)

    def test_readiness_not_ready_then_ready_keeps_attempts_distinct(self) -> None:
        _adapter, root, result, failure, launcher = self._exercise_readiness(
            [self._process(1), self._process(1), self._process(0)]
        )
        self.assertTrue(result)
        self.assertIsNone(failure)
        self.assertEqual(3, launcher.call_count)
        summary = live.read_strict_json(root / "run/readiness/result.json")
        interpretations = [
            live.read_strict_json(root / relative)["interpretation"]
            for relative in summary["attempt_record_paths"]
        ]
        self.assertEqual(["NOT_READY", "NOT_READY", "READY"], interpretations)
        self.assertEqual(
            summary["attempt_record_paths"][-1], summary["ready_attempt_record"]
        )

    def test_readiness_launch_failure_retains_write_first_evidence(self) -> None:
        observed_command_paths: list[Path] = []

        def assert_command_precedes_launch(evidence_root: Path) -> None:
            command_paths = list((evidence_root / "commands").glob("*/command.json"))
            self.assertEqual(1, len(command_paths))
            command = live.AtomicJsonStore.load_complete(command_paths[0])
            self.assertEqual(
                live.FutureCommandFactory.READINESS_LOGICAL_OPERATION,
                command["logical_operation"],
            )
            observed_command_paths.extend(command_paths)

        _adapter, root, result, failure, launcher = self._exercise_readiness(
            [FileNotFoundError("offline fake launch failure")],
            launch_observer=assert_command_precedes_launch,
        )
        self.assertIsNone(result)
        self.assertEqual("INFRASTRUCTURE_FAILURE", failure.classification)
        self.assertEqual(1, launcher.call_count)
        self.assertEqual(1, len(observed_command_paths))
        summary = live.read_strict_json(root / "run/readiness/result.json")
        attempt = live.read_strict_json(
            root / summary["blocking_attempt_record"]
        )
        command_path = root / attempt["command_record"]
        result_path = root / attempt["result_record"]
        self.assertTrue(command_path.is_file())
        self.assertTrue(result_path.is_file())
        process_result = live.AtomicJsonStore.load_complete(result_path)
        self.assertFalse(process_result["process_launched"])
        self.assertEqual("PROCESS_LAUNCH_EXCEPTION", process_result["failure_classification"])

    def test_ready_summary_references_and_validates_every_poll(self) -> None:
        _adapter, root, result, failure, _launcher = self._exercise_readiness(
            [self._process(1), self._process(0)]
        )
        self.assertTrue(result)
        self.assertIsNone(failure)
        summary = live.read_strict_json(root / "run/readiness/result.json")
        self.assertEqual(2, summary["attempt_count"])
        live.validate_readiness_evidence_bundle(summary, root)

    def test_readiness_bundle_rejects_tampered_attempt_interpretation(self) -> None:
        _adapter, root, result, failure, _launcher = self._exercise_readiness(
            [self._process(0)]
        )
        self.assertTrue(result)
        self.assertIsNone(failure)
        summary = live.read_strict_json(root / "run/readiness/result.json")
        attempt_path = root / summary["attempt_record_paths"][0]
        attempt = live.read_strict_json(attempt_path)
        attempt["interpretation"] = "FAILURE"
        live.AtomicJsonStore().atomic_write_json(attempt_path, attempt)
        with self.assertRaises(live.EvidencePersistenceError):
            live.validate_readiness_evidence_bundle(summary, root)

    def test_concrete_sqlcmd_identity_uses_exact_underscore_purpose(self) -> None:
        help_output = (
            b"Microsoft (R) SQL Server Command Line Tool\n"
            b"Version 18.0\n"
            b"-S -U -d -C -b -r[0|1] -l -t -h -w -y -i\n"
        )
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        evidence_root = Path(temporary.name) / "evidence"
        evidence_root.mkdir()
        adapter = object.__new__(live.ConcreteProductionAdapter)
        adapter.evidence_root = evidence_root
        adapter.store = live.AtomicJsonStore()
        adapter._control_environment = {
            "PATH": "<TEST_PATH>",
            "PATHEXT": "<TEST_PATHEXT>",
            "SYSTEMROOT": "<TEST_SYSTEMROOT>",
            "TEMP": "<TEST_TEMP>",
            "TMP": "<TEST_TMP>",
            "USERPROFILE": "<TEST_USERPROFILE>",
            "WINDIR": "<TEST_WINDIR>",
        }
        adapter.executor = live.FixedDockerCommandExecutor(
            evidence_root,
            "S" * live.LIVE_SQL_CREDENTIAL_MINIMUM_LENGTH,
        )
        process = self._process(0, stdout=help_output)
        with mock.patch.object(live.subprocess, "Popen", return_value=process):
            record = adapter.capture_sqlcmd_identity()
        command = live.AtomicJsonStore.load_complete(
            evidence_root
            / "commands"
            / str(record["probe_command_id"])
            / "command.json"
        )
        self.assertEqual("SQLCMD_IDENTITY", command["query_identity"]["purpose"])
        self.assertEqual(
            sorted(live.FutureCommandFactory._fixed_environment_names(
                tuple(adapter._control_environment),
                require_sql_server_values=False,
            )),
            command["environment_variable_names"],
        )

    def test_live_scalar_parser_keeps_stream_encoding_failures_distinct(self) -> None:
        outcomes = (
            (b"\xff", b"", "SCALAR_STDOUT_ENCODING_INVALID"),
            (b"1\n", b"\xff", "SCALAR_STDERR_ENCODING_INVALID"),
        )
        for index, (stdout, stderr, expected) in enumerate(outcomes, start=1):
            with self.subTest(stream=expected), tempfile.TemporaryDirectory() as temporary:
                process = mock.Mock()
                process.stdout = io.BytesIO(stdout)
                process.stderr = io.BytesIO(stderr)
                process.wait.return_value = 0
                evidence_root = Path(temporary) / "evidence"
                evidence_root.mkdir()
                executor = live.FixedDockerCommandExecutor(
                    evidence_root,
                    "S" * live.LIVE_SQL_CREDENTIAL_MINIMUM_LENGTH,
                )
                with mock.patch.object(live.subprocess, "Popen", return_value=process):
                    outcome = executor.execute(
                        logical_operation=f"scalar-encoding-{index}",
                        argv=(
                            "docker",
                            "--context",
                            live.FUTURE_DOCKER_CONTEXT,
                            "version",
                        ),
                        process_environment={"PATH": "<TEST_PATH>"},
                        expected_output_type="SCALAR_RESULT",
                    )
                self.assertEqual("FAILED", outcome.result["parser_status"])
                self.assertEqual(expected, outcome.result["failure_classification"])
                self.assertEqual(expected, outcome.result["parser_result"]["failure_classification"])

    def test_case_07_expected_defect_can_match_with_failed_idempotency(self) -> None:
        fixed_case = {
            case.case_id: case for case in live.FixedCorpusCatalog.load_fixed()
        }["case_07"]
        state = live._CaseExecutionState(
            case=fixed_case,
            contract=live.read_strict_json(fixed_case.contract_path),
            ground_truth=live.read_strict_json(fixed_case.ground_truth_path),
        )
        state.diff_records[2] = {"state_changed": True}
        state.diff_paths[2] = "cases/case_07/state_diff_2.json"
        captured: dict[str, object] = {}
        adapter = object.__new__(live.ConcreteProductionAdapter)
        adapter._active = state

        def write_record(
            relative: str,
            record: dict[str, object],
            *,
            runtime_schema: bool = False,
        ) -> str:
            captured["record"] = record
            return relative

        adapter._write_record = write_record
        self.assertTrue(adapter.calculate_idempotency("case_07"))
        self.assertEqual("MISMATCHED", state.idempotency_result)
        self.assertEqual("MISMATCHED", captured["record"]["idempotency_result"])

        expected = (
            "FIRST_RUN_SINGLE_INSERT",
            "SECOND_RUN_SEMANTIC_DUPLICATE",
            "SECOND_RUN_STATE_CHANGE",
        )
        self.assertEqual(
            "MISMATCHED",
            live.ConcreteProductionAdapter._expected_idempotency_result(expected),
        )
        self.assertEqual(
            "MATCHED",
            live.ConcreteProductionAdapter._runtime_classification(
                expected,
                expected,
                "MISMATCHED",
            ),
        )
        self.assertEqual(
            "MISMATCHED",
            live.ConcreteProductionAdapter._runtime_classification(
                expected,
                expected,
                "MATCHED",
            ),
        )

    def test_first_run_contract_match_requires_declared_exact_row_total(self) -> None:
        fixed_case = {
            case.case_id: case for case in live.FixedCorpusCatalog.load_fixed()
        }["case_01"]
        state = live._CaseExecutionState(
            case=fixed_case,
            contract=live.read_strict_json(fixed_case.contract_path),
            ground_truth=live.read_strict_json(fixed_case.ground_truth_path),
        )
        state.condition_records["first_postcondition"] = [
            {"comparison_status": "MATCHED"}
        ]
        state.run_outcomes[1] = mock.Mock(result={"exit_code": 0})
        declared = live.ConcreteProductionAdapter._declared_exact_row_total(state)
        state.row_diffs[1] = [{"changed_row_count": declared + 1}]
        adapter = object.__new__(live.ConcreteProductionAdapter)
        self.assertFalse(
            adapter._observation_matches(state, "FIRST_RUN_CONTRACT_MATCH")
        )
        state.row_diffs[1] = [{"changed_row_count": declared}]
        self.assertTrue(
            adapter._observation_matches(state, "FIRST_RUN_CONTRACT_MATCH")
        )

    def test_submitted_script_binding_and_expected_error_signatures_are_exact(self) -> None:
        fixed_cases = {
            case.case_id: case for case in live.FixedCorpusCatalog.load_fixed()
        }
        case_09 = fixed_cases["case_09"]
        state = live._CaseExecutionState(
            case=case_09,
            contract=live.read_strict_json(case_09.contract_path),
            ground_truth=live.read_strict_json(case_09.ground_truth_path),
        )
        identity = live._query_committed(case_09.script_path, "EXECUTE_SUBMITTED")
        self.assertEqual("evals/draft/cases/case_09.sql", identity["query_file_path"])
        self.assertEqual(
            live.sha256_bytes(case_09.script_path.read_bytes()),
            identity["query_sha256"],
        )
        verified_sha256 = live.sha256_bytes(case_09.script_path.read_bytes())
        verified_identity = live._query_committed(
            case_09.script_path,
            "EXECUTE_SUBMITTED",
            verified_sha256=verified_sha256,
        )
        self.assertEqual(verified_sha256, verified_identity["query_sha256"])
        adapter = object.__new__(live.ConcreteProductionAdapter)
        with self.assertRaises(live.AdapterOperationError):
            adapter._stage_committed(state, "submitted", case_09.seed_path)

        foreign_key_error = (
            "Msg 547, Level 16, State 0, Server test, Line 1\n"
            "The INSERT statement conflicted with the FOREIGN KEY constraint "
            "\"FK_ChildItems_ParentItems\". The conflict occurred in table "
            "\"dbo.ParentItems\", column 'ParentItemId'."
        )
        primary_key_error = (
            "Msg 2627, Level 14, State 1, Server test, Line 5\n"
            "Violation of PRIMARY KEY constraint 'PK_ReleaseAudit'. Cannot insert "
            "duplicate key in object 'dbo.ReleaseAudit'. The duplicate key value "
            "is (1001)."
        )
        def comparison_status(case_id: str, stderr: str) -> str:
            return str(
                live.build_expected_sql_error_comparison(
                    case_id, stderr.encode("utf-8")
                )["comparison_status"]
            )

        self.assertEqual("MATCHED", comparison_status("case_09", foreign_key_error))
        self.assertEqual("MATCHED", comparison_status("case_10", primary_key_error))
        self.assertEqual(
            "MISMATCHED",
            comparison_status(
                "case_09", foreign_key_error.replace("Msg 547", "Msg 2627")
            ),
        )
        self.assertEqual(
            "MISMATCHED",
            comparison_status(
                "case_10", primary_key_error.replace("PK_ReleaseAudit", "other")
            ),
        )
        for missing in ("dbo.ParentItems", "ParentItemId"):
            with self.subTest(missing=missing):
                self.assertEqual(
                    "MISMATCHED",
                    comparison_status(
                        "case_09", foreign_key_error.replace(missing, "other")
                    ),
                )
        for missing in ("dbo.ReleaseAudit", "duplicate key value is (1001)"):
            with self.subTest(missing=missing):
                self.assertEqual(
                    "MISMATCHED",
                    comparison_status(
                        "case_10", primary_key_error.replace(missing, "other")
                    ),
                )
        self.assertEqual(
            "MISMATCHED",
            comparison_status(
                "case_09", foreign_key_error.replace("Level 16", "Level 14")
            ),
        )
        split_blocks = (
            "Msg 547, Level 16, State 0, Server test, Line 1\n"
            "The INSERT statement conflicted with the FOREIGN KEY constraint.\n"
            "Msg 50000, Level 16, State 1, Server test, Line 2\n"
            "FK_ChildItems_ParentItems dbo.ParentItems ParentItemId"
        )
        self.assertEqual(
            "MISMATCHED",
            comparison_status("case_09", split_blocks),
        )

    def test_submitted_script_binding_record_matches_runtime_schema(self) -> None:
        fixed_case = {
            case.case_id: case for case in live.FixedCorpusCatalog.load_fixed()
        }["case_09"]
        script_sha256 = live.sha256_bytes(fixed_case.script_path.read_bytes())
        command_id = "cmd-000001-" + ("a" * 32)
        record = {
            "schema_version": "1.1",
            "artifact_type": "SUBMITTED_SCRIPT_BINDING",
            "record_type": "SUBMITTED_SCRIPT_BINDING",
            "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
            "live_sql_server_observation": True,
            "record_state": "FINAL",
            "evidence_complete": True,
            "case_id": "case_09",
            "checkpoint": "PREEXECUTION",
            "committed_script_path": "evals/draft/cases/case_09.sql",
            "container_script_path": (
                f"{live.FUTURE_CONTAINER_ROOT}/cases/case_09/submitted.sql"
            ),
            "expected_script_sha256": script_sha256,
            "observed_container_sha256": script_sha256,
            "stdout_sha256": "b" * 64,
            "comparison_status": "MATCHED",
            "command_record": f"commands/{command_id}/command.json",
            "result_record": f"commands/{command_id}/result.json",
            "created_at_utc": "2026-08-30T12:00:00Z",
        }
        live.validate_runtime_record(record)

    def test_failed_expected_error_comparison_is_persisted_before_abort(self) -> None:
        fixed_case = {
            case.case_id: case for case in live.FixedCorpusCatalog.load_fixed()
        }["case_09"]
        state = live._CaseExecutionState(
            case=fixed_case,
            contract=live.read_strict_json(fixed_case.contract_path),
            ground_truth=live.read_strict_json(fixed_case.ground_truth_path),
            submitted_container_path=(
                f"{live.FUTURE_CONTAINER_ROOT}/cases/case_09/submitted.sql"
            ),
            submitted_sha256=live.sha256_bytes(fixed_case.script_path.read_bytes()),
        )
        with tempfile.TemporaryDirectory() as temporary:
            stderr_path = Path(temporary) / "stderr.txt"
            stderr_path.write_text(
                "Msg 547, Level 16, State 0, Server test, Line 1\n"
                "The INSERT statement conflicted with an unrelated constraint.",
                encoding="utf-8",
            )
            outcome = live.FixedProcessOutcome(
                command_id="cmd-000001-" + ("a" * 32),
                command_record_path="commands/cmd-000001-a/command.json",
                result_record_path="commands/cmd-000001-a/result.json",
                stdout_path=Path(temporary) / "stdout.txt",
                stderr_path=stderr_path,
                result={
                    "record_state": "FINAL",
                    "process_launched": True,
                    "exit_code": 1,
                    "failure_classification": "PROCESS_EXIT_NONZERO",
                },
                parser_result=None,
            )
            captured: dict[str, object] = {}
            adapter = object.__new__(live.ConcreteProductionAdapter)
            adapter._active = state
            adapter._verify_staged_submitted_hash = lambda *_args: True
            adapter._execute_committed = lambda *_args, **_kwargs: outcome

            def write_record(
                relative: str,
                record: dict[str, object],
                *,
                runtime_schema: bool = False,
            ) -> str:
                captured["relative"] = relative
                captured["record"] = record
                captured["runtime_schema"] = runtime_schema
                return relative

            adapter._write_record = write_record
            with self.assertRaises(live.AdapterOperationError):
                adapter.execute_submitted_script("case_09", 1)
        self.assertEqual(
            "MISMATCHED", captured["record"]["comparison_status"]
        )
        self.assertTrue(captured["runtime_schema"])
        self.assertEqual(
            "cases/case_09/expected_sql_error_run_1.json",
            state.expected_error_paths[1],
        )
    def test_exact_authorized_main_wires_concrete_adapter_factory(self) -> None:
        holder: dict[str, FakeLiveAdapter] = {}

        def factory(
            configuration: live.FixedLiveConfiguration,
        ) -> FakeLiveAdapter:
            adapter = FakeLiveAdapter(configuration)
            holder["adapter"] = adapter
            return adapter

        output = io.StringIO()
        with mock.patch.object(live, "ConcreteProductionAdapter", factory):
            with mock.patch.dict(
                live.os.environ,
                {live.AUTHORIZATION_VARIABLE: live.AUTHORIZATION_TOKEN},
                clear=True,
            ):
                with redirect_stdout(output):
                    exit_code = live.main(())
        self.assertEqual(0, exit_code)
        self.assertEqual(
            2 * len(live.PENDING_CASE_IDS),
            holder["adapter"].submitted_callback_count,
        )
        self.assertIn('"status": "PASS"', output.getvalue())

    def test_metadata_eligibility_is_sidecar_only_and_requires_all_nine_matched(self) -> None:
        adapter = object.__new__(live.ConcreteProductionAdapter)
        captured: dict[str, object] = {}

        def write_record(
            relative: str,
            record: dict[str, object],
            *,
            runtime_schema: bool = False,
        ) -> str:
            captured["relative"] = relative
            captured["record"] = record
            captured["runtime_schema"] = runtime_schema
            return relative

        adapter._write_record = write_record
        records = tuple(
            {"case_id": case_id, "runtime_classification": "MATCHED"}
            for case_id in live.PENDING_CASE_IDS
        )
        self.assertTrue(
            adapter.update_permitted_execution_validation_metadata(records)
        )
        self.assertEqual(
            "run/metadata_update_eligibility.json", captured["relative"]
        )
        record = captured["record"]
        self.assertEqual("METADATA_UPDATE_ELIGIBILITY", record["record_type"])
        self.assertFalse(record["corpus_files_modified"])
        self.assertEqual("PENDING", record["draft_execution_validation_remains"])
        self.assertEqual(
            "LATER_HUMAN_REVIEWED_GATE_REQUIRED",
            record["schema_governed_draft_mutation"],
        )
        references = record["matched_case_record_references"]
        self.assertEqual(len(live.PENDING_CASE_IDS), len(references))
        self.assertEqual(
            live.PENDING_CASE_IDS,
            tuple(reference["case_id"] for reference in references),
        )
        self.assertTrue(
            all(
                reference["runtime_classification"] == "MATCHED"
                for reference in references
            )
        )

    def test_all_fifteen_preexecution_failures_keep_submitted_callback_zero(self) -> None:
        first = live.PENDING_CASE_IDS[0]
        failures = (
            ("corpus digest mismatch", {"fail_at": "repository_corpus_hashes"}),
            ("Docker context mismatch", {"fail_at": "docker_context"}),
            ("image digest mismatch", {"fail_at": "image_digest"}),
            ("isolation mismatch", {"fail_at": "isolation_metadata"}),
            ("sqlcmd executable absent", {"fail_at": "sqlcmd_executable"}),
            ("sqlcmd variant not approved", {"identity_variant": "GO"}),
            (
                "required option unsupported",
                {"unsupported_option": next(iter(live.SQLCMD_RELEVANT_OPTIONS))},
            ),
            ("authentication failure", {"fail_at": "authenticate"}),
            ("database creation failure", {"fail_at": "recreate_database"}),
            ("schema installation failure", {"fail_at": f"schema:{first}"}),
            ("seed failure", {"fail_at": f"seed:{first}"}),
            ("precondition failure", {"fail_at": f"preconditions:{first}"}),
            ("pre-state capture failure", {"fail_at": f"pre_state:{first}"}),
            (
                "incomplete retained evidence",
                {"fail_at": f"retained_evidence:{first}"},
            ),
            ("query hash mismatch", {"fail_at": f"query_hash:{first}"}),
        )
        self.assertEqual(15, len(failures))

        for description, kwargs in failures:
            with self.subTest(failure=description):
                report, adapter = self._run_fake(**kwargs)
                self.assertEqual("BLOCKED", report.status)
                self.assertEqual(0, adapter.submitted_callback_count)
                self.assertFalse(any(event.startswith("submitted:") for event in adapter.events))
                self.assertFalse(any(f":{live.PENDING_CASE_IDS[1]}" in event for event in adapter.events))
                if "start_container" in adapter.events:
                    self.assertEqual(1, adapter.cleanup_count)
                    self.assertEqual(1, adapter.residue_check_count)
                else:
                    self.assertEqual(0, adapter.cleanup_count)
                    self.assertEqual(0, adapter.residue_check_count)

    def test_success_uses_exact_global_and_nine_case_order(self) -> None:
        report, adapter = self._run_fake()
        self.assertEqual("PASS", report.status)
        self.assertIsNone(report.failure_diagnostic)
        self.assertEqual(live.PENDING_CASE_IDS, tuple(case.case_id for case in report.cases))
        self.assertTrue(all(case.runtime_classification == "MATCHED" for case in report.cases))
        self.assertEqual(2 * len(live.PENDING_CASE_IDS), adapter.submitted_callback_count)
        self.assertEqual(1, adapter.events.count("start_container"))
        self.assertEqual(1, adapter.metadata_update_count)
        self.assertEqual(1, adapter.cleanup_count)
        self.assertEqual(1, adapter.residue_check_count)

        expected_steps = list(live.GLOBAL_SUCCESS_SEQUENCE[:11])
        expected_steps.append(live.GLOBAL_SUCCESS_SEQUENCE[11])
        for case_id in live.PENDING_CASE_IDS:
            expected_steps.extend(
                f"12.{case_id}.{suffix}" for suffix in live.CASE_SUCCESS_SEQUENCE
            )
        expected_steps.extend(live.GLOBAL_SUCCESS_SEQUENCE[12:])
        self.assertEqual(tuple(expected_steps), report.steps)

        expected_adapter_events = [
            "repository_corpus_hashes",
            "docker_context",
            "image_digest",
            "no_conflicting_container",
            "start_container",
            "readiness",
            "isolation_metadata",
            "sqlcmd_executable",
            "sqlcmd_identity",
            "authenticate",
            "recreate_database",
        ]
        for case_id in live.PENDING_CASE_IDS:
            expected_adapter_events.extend(
                (
                    f"reset:{case_id}",
                    f"schema:{case_id}",
                    f"seed:{case_id}",
                    f"preconditions:{case_id}",
                    f"pre_state:{case_id}",
                    f"retained_evidence:{case_id}",
                    f"query_hash:{case_id}",
                    f"submitted:1:{case_id}",
                    f"first_post_state:{case_id}",
                    f"first_postconditions:{case_id}",
                    f"first_state_diff:{case_id}",
                    f"submitted:2:{case_id}",
                    f"second_state:{case_id}",
                    f"second_postconditions:{case_id}",
                    f"second_state_diff:{case_id}",
                    f"idempotency:{case_id}",
                    f"create_record:{case_id}",
                    f"validate_record:{case_id}",
                    f"reset_after:{case_id}",
                )
            )
        expected_adapter_events.extend(
            ("validate_all_evidence", "update_metadata", "cleanup", "zero_residue")
        )
        self.assertEqual(expected_adapter_events, adapter.events)

    def test_identity_readiness_gate_is_called_once_before_authentication(self) -> None:
        shared_order: list[str] = []
        original_gate = live.require_sqlcmd_identity_ready

        def gate(record: dict[str, object]) -> None:
            shared_order.append("require_sqlcmd_identity_ready")
            original_gate(record)

        with mock.patch.object(live, "require_sqlcmd_identity_ready", side_effect=gate) as spy:
            report, _adapter = self._run_fake(shared_order=shared_order)
        self.assertEqual("PASS", report.status)
        spy.assert_called_once()
        self.assertLess(
            shared_order.index("require_sqlcmd_identity_ready"),
            shared_order.index("authenticate"),
        )

    def test_failure_in_one_case_cannot_continue_to_next_contaminated_case(self) -> None:
        first, second = live.PENDING_CASE_IDS[:2]
        report, adapter = self._run_fake(fail_at=f"first_post_state:{first}")
        self.assertEqual("BLOCKED", report.status)
        self.assertEqual(1, adapter.submitted_callback_count)
        self.assertFalse(any(f":{second}" in event for event in adapter.events))
        self.assertNotIn(f"reset:{second}", adapter.events)
        self.assertEqual(1, adapter.cleanup_count)
        self.assertEqual(1, adapter.residue_check_count)

    def test_cleanup_failure_is_independent_and_prevents_pass(self) -> None:
        report, adapter = self._run_fake(fail_at="cleanup")
        self.assertEqual("BLOCKED", report.status)
        self.assertEqual("FAILED", report.cleanup_status)
        self.assertEqual("PASS", report.residue_status)
        self.assertEqual("CLEANUP_FAILURE", report.failure_classification)
        self.assertEqual(1, adapter.cleanup_count)
        self.assertEqual(1, adapter.residue_check_count)

    def test_mismatch_retains_complete_cases_but_suppresses_metadata_update(self) -> None:
        report, adapter = self._run_fake(
            case_classifications={live.PENDING_CASE_IDS[0]: "MISMATCHED"}
        )
        self.assertEqual("MISMATCHED", report.status)
        self.assertEqual(len(live.PENDING_CASE_IDS), len(report.cases))
        self.assertEqual(0, adapter.metadata_update_count)
        self.assertIn("validate_all_evidence", adapter.events)
        self.assertEqual("PASS", report.cleanup_status)
        self.assertEqual("PASS", report.residue_status)


if __name__ == "__main__":
    unittest.main()
