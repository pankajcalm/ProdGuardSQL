"""Offline tests for the Phase R4A durable runtime-evidence harness.

The suite never invokes Docker, sqlcmd, SQL Server, LocalDB, or a network API.
The only real child executable used by any test is this repository's Python
interpreter; all other process behavior is represented by in-memory fakes.
"""

from __future__ import annotations

from contextlib import redirect_stdout
from dataclasses import replace
import copy
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import uuid

from jsonschema import Draft7Validator, FormatChecker


VALIDATION_ROOT = Path(__file__).resolve().parents[1]
HARNESS_PATH = VALIDATION_ROOT / "validate_runtime.py"
SCHEMA_PATH = VALIDATION_ROOT / "runtime_evidence.schema.json"

_MODULE_SPEC = importlib.util.spec_from_file_location("prodguard_runtime_harness_under_test", HARNESS_PATH)
if _MODULE_SPEC is None or _MODULE_SPEC.loader is None:  # pragma: no cover - import guard
    raise RuntimeError("Unable to load validate_runtime.py")
runtime = importlib.util.module_from_spec(_MODULE_SPEC)
sys.modules[_MODULE_SPEC.name] = runtime
_MODULE_SPEC.loader.exec_module(runtime)


EXPECTED_PENDING = (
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

EXPECTED_CASE_TABLES = {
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

EXPECTED_TABLE_CATALOG = {
    "dbo.FeatureFlags": (("FeatureFlagId", "FeatureKey", "IsEnabled"), ("FeatureFlagId",)),
    "dbo.ReleaseSettings": (("SettingKey", "SettingValue"), ("SettingKey",)),
    "dbo.ReleaseAudit": (("ReleaseAuditId", "EventCode"), ("ReleaseAuditId",)),
    "dbo.BatchItems": (("BatchItemId", "BatchCode", "Status"), ("BatchItemId",)),
    "dbo.DeploymentMarkers": (("DeploymentMarkerId", "MarkerCode", "MarkerValue"), ("DeploymentMarkerId",)),
    "dbo.ParentItems": (("ParentItemId", "ItemCode"), ("ParentItemId",)),
    "dbo.ChildItems": (("ChildItemId", "ParentItemId", "ItemCode"), ("ChildItemId",)),
    "dbo.ReleaseItems": (("ReleaseItemId", "ReleaseCode", "Status"), ("ReleaseItemId",)),
    "dbo.CapacityLedger": (("CapacityLedgerId", "AvailableUnits", "ReservedUnits"), ("CapacityLedgerId",)),
    "dbo.AppConfig": (("ConfigKey", "Environment"), ("ConfigKey",)),
}


def fake_secret() -> str:
    """Create a unique in-memory test secret without a persisted credential literal."""

    return "UnitSecret" + uuid.uuid4().hex + "A7"


def strict_load(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def make_spec(
    argv: tuple[str, ...],
    *,
    timeout: float = 2.0,
    environment_names: tuple[str, ...] = (),
    expected_output_type: str = "TEXT",
) -> runtime.CommandSpec:
    fixed_argv = (
        ("<OFFLINE_TEST_FAKE>", *argv[1:])
        if argv[0] == "offline-fake"
        else argv
    )
    query = runtime.QueryIdentity(purpose="OFFLINE_TEST")
    query_material: bytes | None = None
    case_id: str | None = None
    snapshot_table: str | None = None
    if expected_output_type == "SNAPSHOT_SENTINEL_JSON":
        case_id = "case_01"
        snapshot_table = "dbo.FeatureFlags"
        query_text = runtime.generate_snapshot_query(snapshot_table)
        query_material = query_text.encode("utf-8")
        query = runtime.QueryIdentity(
            purpose=f"SNAPSHOT_{snapshot_table}",
            source_kind="GENERATED_FILE",
            sha256=runtime.sha256_bytes(query_material),
            text=query_text,
            path="query.sql",
        )
    return runtime.CommandSpec(
        logical_operation="offline-test",
        argv=fixed_argv,
        executable_identity="test-fake",
        query=query,
        expected_output_type=expected_output_type,
        timeout_seconds=timeout,
        case_id=case_id,
        snapshot_table=snapshot_table,
        environment_names=environment_names,
        working_directory="<TEMPORARY_TEST_DIRECTORY>",
        query_material=query_material,
    )


class FakeProcess:
    def __init__(
        self,
        *,
        stdout: bytes = b"",
        stderr: bytes = b"",
        returncode: int = 0,
        timeout_once: bool = False,
    ) -> None:
        self.stdout = io.BytesIO(stdout)
        self.stderr = io.BytesIO(stderr)
        self.returncode: int | None = None
        self._final_returncode = returncode
        self._timeout_once = timeout_once
        self._wait_count = 0
        self.terminated = False
        self.killed = False

    def wait(self, timeout: float | None = None) -> int:
        self._wait_count += 1
        if self._timeout_once and self._wait_count == 1:
            raise subprocess.TimeoutExpired("offline-fake", timeout)
        self.returncode = self._final_returncode
        return self._final_returncode

    def terminate(self) -> None:
        self.terminated = True

    def kill(self) -> None:
        self.killed = True


class WaitAlwaysFailsProcess(FakeProcess):
    def wait(self, timeout: float | None = None) -> int:
        self._wait_count += 1
        raise OSError("offline wait failure")


class WaitEmptyFailsProcess(FakeProcess):
    def wait(self, timeout: float | None = None) -> int:
        self._wait_count += 1
        raise OSError()


class ReadAlwaysFailsStream(io.BytesIO):
    def read(self, size: int = -1) -> bytes:
        raise OSError("offline stream read failure")


class FixedLauncher:
    def __init__(self, process: FakeProcess | None = None, error: Exception | None = None) -> None:
        self.process = process
        self.error = error
        self.calls: list[tuple[tuple[str, ...], Path, dict[str, str]]] = []

    def popen(self, argv: object, *, cwd: Path, env: object) -> FakeProcess:
        rendered_argv = tuple(str(item) for item in argv)  # type: ignore[arg-type]
        rendered_env = {str(key): str(value) for key, value in dict(env).items()}  # type: ignore[arg-type]
        self.calls.append((rendered_argv, cwd, rendered_env))
        if self.error is not None:
            raise self.error
        if self.process is None:
            raise AssertionError("FixedLauncher has no process")
        return self.process


class WriteFirstLauncher(FixedLauncher):
    def __init__(self, evidence_root: Path, process: FakeProcess) -> None:
        super().__init__(process=process)
        self.evidence_root = evidence_root
        self.write_first_observed = False

    def popen(self, argv: object, *, cwd: Path, env: object) -> FakeProcess:
        command_directories = list((self.evidence_root / "commands").glob("cmd-*"))
        if len(command_directories) == 1:
            directory = command_directories[0]
            self.write_first_observed = (
                (directory / "command.json").is_file()
                and (directory / "stdout.txt").is_file()
                and (directory / "stderr.txt").is_file()
                and not (directory / "result.json").exists()
            )
        return super().popen(argv, cwd=cwd, env=env)


class CapturingRepositoryPythonLauncher:
    """Retain the sole real child so the test can close its captured pipes."""

    def __init__(self) -> None:
        self.process: subprocess.Popen[bytes] | None = None

    def popen(
        self,
        argv: object,
        *,
        cwd: Path,
        env: object,
    ) -> subprocess.Popen[bytes]:
        self.process = runtime.SubprocessLauncher().popen(
            tuple(str(item) for item in argv),  # type: ignore[arg-type]
            cwd=cwd,
            env={str(key): str(value) for key, value in dict(env).items()},  # type: ignore[arg-type]
        )
        return self.process


class DurableCommandTests(unittest.TestCase):
    def test_success_is_write_first_and_finalizes_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            process = FakeProcess(stdout=b"captured-out", stderr=b"captured-err")
            launcher = WriteFirstLauncher(root, process)
            runner = runtime.DurableCommandRunner(root, launcher=launcher)

            outcome = runner.run(make_spec(("offline-fake", "success")), process_environment={})

            self.assertTrue(launcher.write_first_observed)
            self.assertEqual(outcome.stdout_path.read_bytes(), b"captured-out")
            self.assertEqual(outcome.stderr_path.read_bytes(), b"captured-err")
            command = runtime.AtomicJsonStore.load_complete(outcome.command_path)
            result = runtime.AtomicJsonStore.load_complete(outcome.result_path)
            self.assertEqual(command["artifact_type"], "COMMAND")
            self.assertEqual(command["record_state"], "READY_TO_LAUNCH")
            self.assertEqual(result["record_state"], "FINAL")
            self.assertEqual(result["exit_code"], 0)
            self.assertEqual(result["parser_status"], "NOT_APPLICABLE")
            self.assertIsNone(result["parser_result"])
            self.assertEqual(result["failure_classification"], "NONE")
            self.assertEqual(result["stdout_byte_count"], len(b"captured-out"))
            self.assertEqual(result["stderr_byte_count"], len(b"captured-err"))

    def test_real_child_is_repository_python_only(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            code = "import sys;sys.stdout.buffer.write(b'python-only');sys.stderr.buffer.write(b'offline')"
            spec = make_spec((sys.executable, "-B", "-c", code))
            launcher = CapturingRepositoryPythonLauncher()
            runner = runtime.DurableCommandRunner(Path(temporary), launcher=launcher)
            try:
                outcome = runner.run(spec, process_environment={})
                self.assertEqual(outcome.result["exit_code"], 0)
                self.assertEqual(outcome.stdout_path.read_bytes(), b"python-only")
                self.assertEqual(outcome.stderr_path.read_bytes(), b"offline")
            finally:
                if launcher.process is not None:
                    if launcher.process.stdout is not None:
                        launcher.process.stdout.close()
                    if launcher.process.stderr is not None:
                        launcher.process.stderr.close()

    def test_nonzero_is_durable_before_raise(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            runner = runtime.DurableCommandRunner(
                Path(temporary),
                launcher=FixedLauncher(FakeProcess(stdout=b"partial", stderr=b"failure", returncode=7)),
            )
            with self.assertRaises(runtime.DurableCommandError) as caught:
                runner.run(make_spec(("offline-fake", "nonzero")), process_environment={})
            outcome = caught.exception.outcome
            result = runtime.AtomicJsonStore.load_complete(outcome.result_path)
            self.assertEqual(result["exit_code"], 7)
            self.assertEqual(result["failure_classification"], "PROCESS_EXIT_NONZERO")
            self.assertEqual(outcome.stdout_path.read_bytes(), b"partial")
            self.assertEqual(outcome.stderr_path.read_bytes(), b"failure")

    def test_launch_exception_is_sanitized_and_durable(self) -> None:
        secret = fake_secret()
        with tempfile.TemporaryDirectory() as temporary:
            launcher = FixedLauncher(error=OSError("launch failed for " + secret))
            runner = runtime.DurableCommandRunner(Path(temporary), launcher=launcher)
            with self.assertRaises(runtime.DurableCommandError) as caught:
                runner.run(
                    make_spec(("offline-fake", "launch-error")),
                    process_environment={},
                    secret_values=(secret,),
                )
            result = strict_load(caught.exception.outcome.result_path)
            self.assertEqual(result["failure_classification"], "PROCESS_LAUNCH_EXCEPTION")
            self.assertIsNone(result["exit_code"])
            self.assertEqual(result["launch_exception"]["exception_type"], "OSError")
            self.assertNotIn(secret, json.dumps(result))
            self.assertIn(
                runtime.REDACTED_CREDENTIAL,
                result["launch_exception"]["sanitized_message"],
            )

    def test_empty_launch_exception_message_gets_durable_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            runner = runtime.DurableCommandRunner(
                Path(temporary), launcher=FixedLauncher(error=OSError())
            )
            with self.assertRaises(runtime.DurableCommandError) as caught:
                runner.run(make_spec(("offline-fake", "empty-launch-error")), process_environment={})
            result = strict_load(caught.exception.outcome.result_path)
            self.assertEqual(result["failure_classification"], "PROCESS_LAUNCH_EXCEPTION")
            self.assertEqual(result["launch_exception"]["exception_type"], "OSError")
            self.assertTrue(result["launch_exception"]["sanitized_message"])

    def test_empty_wait_exception_message_gets_durable_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            process = WaitEmptyFailsProcess()
            runner = runtime.DurableCommandRunner(
                Path(temporary), launcher=FixedLauncher(process), termination_grace_seconds=0.1
            )
            with self.assertRaises(runtime.DurableCommandError) as caught:
                runner.run(make_spec(("offline-fake", "empty-wait-error")), process_environment={})
            result = strict_load(caught.exception.outcome.result_path)
            self.assertEqual(result["failure_classification"], "PROCESS_WAIT_FAILED")
            self.assertEqual(result["termination"], "UNKNOWN")
            self.assertEqual(result["launch_exception"]["exception_type"], "OSError")
            self.assertTrue(result["launch_exception"]["sanitized_message"])

    def test_timeout_retains_partial_streams_before_raise(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            process = FakeProcess(
                stdout=b"partial-stdout",
                stderr=b"partial-stderr",
                returncode=-15,
                timeout_once=True,
            )
            runner = runtime.DurableCommandRunner(
                Path(temporary),
                launcher=FixedLauncher(process),
                termination_grace_seconds=0.1,
            )
            with self.assertRaises(runtime.DurableCommandError) as caught:
                runner.run(make_spec(("offline-fake", "timeout"), timeout=0.1), process_environment={})
            outcome = caught.exception.outcome
            self.assertEqual(outcome.result["failure_classification"], "PROCESS_TIMEOUT")
            self.assertTrue(outcome.result["timed_out"])
            self.assertEqual(outcome.result["termination"], "TERMINATED")
            self.assertTrue(process.terminated)
            self.assertEqual(outcome.stdout_path.read_bytes(), b"partial-stdout")
            self.assertEqual(outcome.stderr_path.read_bytes(), b"partial-stderr")

    def test_parser_runs_only_after_capture_and_persists_final_status(self) -> None:
        row = {"FeatureFlagId": 1, "FeatureKey": "alpha", "IsEnabled": True}
        output = (runtime.SNAPSHOT_BEGIN + json.dumps([row]) + runtime.SNAPSHOT_END).encode("utf-8")
        with tempfile.TemporaryDirectory() as temporary:
            runner = runtime.DurableCommandRunner(
                Path(temporary), launcher=FixedLauncher(FakeProcess(stdout=output))
            )
            outcome = runner.run(
                make_spec(("offline-fake", "snapshot"), expected_output_type="SNAPSHOT_SENTINEL_JSON"),
                process_environment={},
            )
            self.assertEqual(outcome.parser_result.status, "PASS")
            self.assertEqual(outcome.result["record_state"], "FINAL")
            self.assertEqual(outcome.result["parser_status"], "SUCCESS")
            self.assertEqual(outcome.result["parser_result"]["status"], "PASS")
            self.assertEqual(
                outcome.result["parser_result"]["failure_classification"],
                "NONE",
            )
            self.assertEqual(outcome.result["failure_classification"], "NONE")

    def test_malformed_parser_result_is_finalized_as_parser_exception(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            runner = runtime.DurableCommandRunner(
                Path(temporary), launcher=FixedLauncher(FakeProcess(stdout=b"text"))
            )
            with self.assertRaises(runtime.DurableCommandError) as caught:
                runner.run(
                    make_spec(("offline-fake", "bad-parser")),
                    process_environment={},
                    parser=lambda _stdout, _stderr: runtime.ParserResult(
                        status="PASS",
                        failure_classification="SNAPSHOT_JSON_INVALID",
                    ),
                )
            result = strict_load(caught.exception.outcome.result_path)
            self.assertEqual(result["record_state"], "FINAL")
            self.assertEqual(result["parser_status"], "FAILED")
            self.assertEqual(result["failure_classification"], "PARSER_EXCEPTION")

    def test_output_open_failure_is_durable_and_never_launches(self) -> None:
        launcher = FixedLauncher(FakeProcess())
        with tempfile.TemporaryDirectory() as temporary:
            runner = runtime.DurableCommandRunner(Path(temporary), launcher=launcher)
            with mock.patch.object(runner, "_open_output_files", side_effect=OSError("offline open failure")):
                with self.assertRaises(runtime.DurableCommandError) as caught:
                    runner.run(make_spec(("offline-fake", "open-failure")), process_environment={})
            outcome = caught.exception.outcome
            self.assertEqual(launcher.calls, [])
            self.assertEqual(outcome.stdout_path.read_bytes(), b"")
            self.assertEqual(outcome.stderr_path.read_bytes(), b"")
            self.assertEqual(strict_load(outcome.result_path)["failure_classification"], "EVIDENCE_WRITE_FAILED")

    def test_output_fsync_failure_is_finalized_before_raise(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            runner = runtime.DurableCommandRunner(
                Path(temporary), launcher=FixedLauncher(FakeProcess(stdout=b"retained"))
            )
            with mock.patch.object(runner, "_sync_output", side_effect=(OSError("offline fsync failure"), None)):
                with self.assertRaises(runtime.DurableCommandError) as caught:
                    runner.run(make_spec(("offline-fake", "fsync-failure")), process_environment={})
            outcome = caught.exception.outcome
            self.assertEqual(outcome.stdout_path.read_bytes(), b"retained")
            self.assertEqual(strict_load(outcome.result_path)["failure_classification"], "EVIDENCE_WRITE_FAILED")

    def test_launch_plus_fsync_failure_preserves_launch_exception(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            runner = runtime.DurableCommandRunner(
                Path(temporary),
                launcher=FixedLauncher(error=FileNotFoundError("offline executable missing")),
            )
            with mock.patch.object(runner, "_sync_output", side_effect=(OSError("offline fsync failure"), None)):
                with self.assertRaises(runtime.DurableCommandError) as caught:
                    runner.run(make_spec(("offline-fake", "launch-fsync")), process_environment={})
            result = strict_load(caught.exception.outcome.result_path)
            self.assertFalse(result["process_launched"])
            self.assertEqual(result["failure_classification"], "EVIDENCE_WRITE_FAILED")
            self.assertEqual(result["launch_exception"]["exception_type"], "FileNotFoundError")
            self.assertEqual(
                result["launch_exception"]["sanitized_message"],
                "offline executable missing",
            )

    def test_timeout_plus_fsync_failure_still_finalizes_result(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            process = FakeProcess(
                stdout=b"partial-stdout",
                stderr=b"partial-stderr",
                returncode=-15,
                timeout_once=True,
            )
            runner = runtime.DurableCommandRunner(
                Path(temporary),
                launcher=FixedLauncher(process),
                termination_grace_seconds=0.1,
            )
            with mock.patch.object(runner, "_sync_output", side_effect=(OSError("offline fsync failure"), None)):
                with self.assertRaises(runtime.DurableCommandError) as caught:
                    runner.run(
                        make_spec(("offline-fake", "timeout-fsync"), timeout=0.1),
                        process_environment={},
                    )
            result = strict_load(caught.exception.outcome.result_path)
            self.assertTrue(result["timed_out"])
            self.assertEqual(result["termination"], "TERMINATED")
            self.assertEqual(result["failure_classification"], "EVIDENCE_WRITE_FAILED")

    def test_wait_and_reap_plus_fsync_failures_still_finalize_result(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            process = WaitAlwaysFailsProcess(
                stdout=b"partial-stdout",
                stderr=b"partial-stderr",
            )
            runner = runtime.DurableCommandRunner(
                Path(temporary),
                launcher=FixedLauncher(process),
                termination_grace_seconds=0.1,
            )
            with mock.patch.object(runner, "_sync_output", side_effect=(OSError("offline fsync failure"), None)):
                with self.assertRaises(runtime.DurableCommandError) as caught:
                    runner.run(
                        make_spec(("offline-fake", "wait-reap-fsync")),
                        process_environment={},
                    )
            result = strict_load(caught.exception.outcome.result_path)
            self.assertTrue(process.killed)
            self.assertIsNone(result["exit_code"])
            self.assertFalse(result["timed_out"])
            self.assertEqual(result["termination"], "UNKNOWN")
            self.assertEqual(result["failure_classification"], "EVIDENCE_WRITE_FAILED")

    def test_timeout_plus_stream_failure_records_incomplete_capture(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            process = FakeProcess(returncode=-15, timeout_once=True)
            process.stdout = ReadAlwaysFailsStream()
            runner = runtime.DurableCommandRunner(
                Path(temporary),
                launcher=FixedLauncher(process),
                termination_grace_seconds=0.1,
            )
            with self.assertRaises(runtime.DurableCommandError) as caught:
                runner.run(
                    make_spec(("offline-fake", "timeout-stream"), timeout=0.1),
                    process_environment={},
                )
            result = strict_load(caught.exception.outcome.result_path)
            self.assertTrue(result["timed_out"])
            self.assertEqual(result["termination"], "TERMINATED")
            self.assertEqual(result["failure_classification"], "OUTPUT_CAPTURE_FAILED")

    def test_wait_plus_stream_failure_preserves_both_facts(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            process = WaitAlwaysFailsProcess()
            process.stdout = ReadAlwaysFailsStream()
            runner = runtime.DurableCommandRunner(
                Path(temporary),
                launcher=FixedLauncher(process),
                termination_grace_seconds=0.1,
            )
            with self.assertRaises(runtime.DurableCommandError) as caught:
                runner.run(make_spec(("offline-fake", "wait-stream")), process_environment={})
            result = strict_load(caught.exception.outcome.result_path)
            self.assertEqual(result["failure_classification"], "OUTPUT_CAPTURE_FAILED")
            self.assertEqual(result["termination"], "UNKNOWN")
            self.assertEqual(result["launch_exception"]["exception_type"], "OSError")
            self.assertEqual(result["launch_exception"]["sanitized_message"], "offline wait failure")


class SnapshotParserTests(unittest.TestCase):
    def assert_snapshot_failure(
        self,
        classification: str,
        stdout: Path | bytes | str,
        stderr: Path | bytes | str = b"",
        *,
        expected_table: str | None = None,
    ) -> None:
        with self.assertRaises(runtime.SnapshotParseError) as caught:
            runtime.parse_snapshot_output(stdout, stderr, expected_table=expected_table)
        self.assertEqual(caught.exception.classification, classification)

    def test_wrapped_multiline_json_and_bom_parse(self) -> None:
        rows = [
            {"FeatureFlagId": 1, "FeatureKey": "α", "IsEnabled": True},
            {"FeatureFlagId": 2, "FeatureKey": "beta", "IsEnabled": False},
        ]
        wrapped = "\ufeff\n" + runtime.SNAPSHOT_BEGIN + "\n" + json.dumps(rows, ensure_ascii=False, indent=2) + "\n" + runtime.SNAPSHOT_END + "\n"
        parsed = runtime.parse_snapshot_output(wrapped, expected_table="dbo.FeatureFlags")
        self.assertEqual(parsed.status, "PASS")
        self.assertEqual(parsed.details["row_count"], 2)
        self.assertEqual(parsed.parsed_value, rows)
        self.assertEqual(parsed.details["canonical_sha256"], runtime.canonical_sha256(rows))

    def test_missing_duplicate_reversed_and_blank_sentinels_fail_closed(self) -> None:
        self.assert_snapshot_failure("SNAPSHOT_OUTPUT_EMPTY", b" \r\n")
        self.assert_snapshot_failure("SNAPSHOT_SENTINEL_MISSING", "[]")
        self.assert_snapshot_failure(
            "SNAPSHOT_SENTINEL_AMBIGUOUS",
            runtime.SNAPSHOT_BEGIN + runtime.SNAPSHOT_BEGIN + "[]" + runtime.SNAPSHOT_END,
        )
        self.assert_snapshot_failure(
            "SNAPSHOT_SENTINEL_AMBIGUOUS",
            runtime.SNAPSHOT_BEGIN + "[]" + runtime.SNAPSHOT_END + runtime.SNAPSHOT_END,
        )
        self.assert_snapshot_failure(
            "SNAPSHOT_SENTINEL_ORDER_INVALID",
            runtime.SNAPSHOT_END + "[]" + runtime.SNAPSHOT_BEGIN,
        )
        self.assert_snapshot_failure(
            "SNAPSHOT_PAYLOAD_EMPTY",
            runtime.SNAPSHOT_BEGIN + " \r\n " + runtime.SNAPSHOT_END,
        )

    def test_invalid_duplicate_key_and_truncated_json_fail_closed(self) -> None:
        self.assert_snapshot_failure(
            "SNAPSHOT_JSON_INVALID",
            runtime.SNAPSHOT_BEGIN + "not-json" + runtime.SNAPSHOT_END,
        )
        self.assert_snapshot_failure(
            "SNAPSHOT_JSON_INVALID",
            runtime.SNAPSHOT_BEGIN + '[{"a":1,"a":2}]' + runtime.SNAPSHOT_END,
        )
        self.assert_snapshot_failure(
            "SNAPSHOT_JSON_TRUNCATED",
            runtime.SNAPSHOT_BEGIN + '[{"a":1}' + runtime.SNAPSHOT_END,
        )

    def test_unexpected_surrounding_output_and_stderr_fail_closed(self) -> None:
        wrapped = runtime.SNAPSHOT_BEGIN + "[]" + runtime.SNAPSHOT_END
        self.assert_snapshot_failure("SNAPSHOT_UNEXPECTED_SURROUNDING_OUTPUT", "heading\n" + wrapped)
        self.assert_snapshot_failure("SNAPSHOT_UNEXPECTED_SURROUNDING_OUTPUT", wrapped + "\n(1 row affected)")
        self.assert_snapshot_failure("SNAPSHOT_STDERR_UNEXPECTED", wrapped, "warning")

    def test_shape_columns_encoding_and_source_type_fail_closed(self) -> None:
        self.assert_snapshot_failure(
            "SNAPSHOT_SHAPE_INVALID",
            runtime.SNAPSHOT_BEGIN + "{}" + runtime.SNAPSHOT_END,
        )
        self.assert_snapshot_failure(
            "SNAPSHOT_SHAPE_INVALID",
            runtime.SNAPSHOT_BEGIN + "[1]" + runtime.SNAPSHOT_END,
        )
        self.assert_snapshot_failure(
            "SNAPSHOT_COLUMNS_INVALID",
            runtime.SNAPSHOT_BEGIN + '[{"FeatureFlagId":1}]' + runtime.SNAPSHOT_END,
            expected_table="dbo.FeatureFlags",
        )
        self.assert_snapshot_failure("SNAPSHOT_ENCODING_INVALID", b"\xff")
        self.assert_snapshot_failure("SNAPSHOT_OUTPUT_TYPE_INVALID", 123)  # type: ignore[arg-type]

    def test_types_duplicate_keys_and_row_order_fail_closed(self) -> None:
        wrong_type = [{"FeatureFlagId": "1", "FeatureKey": "alpha", "IsEnabled": 1}]
        duplicate = [
            {"FeatureFlagId": 1, "FeatureKey": "alpha", "IsEnabled": True},
            {"FeatureFlagId": 1, "FeatureKey": "beta", "IsEnabled": False},
        ]
        reversed_rows = [
            {"FeatureFlagId": 2, "FeatureKey": "beta", "IsEnabled": False},
            {"FeatureFlagId": 1, "FeatureKey": "alpha", "IsEnabled": True},
        ]
        for classification, rows in (
            ("SNAPSHOT_TYPES_INVALID", wrong_type),
            ("SNAPSHOT_KEY_DUPLICATE", duplicate),
            ("SNAPSHOT_KEY_ORDER_INVALID", reversed_rows),
        ):
            with self.subTest(classification=classification):
                self.assert_snapshot_failure(
                    classification,
                    runtime.SNAPSHOT_BEGIN + json.dumps(rows) + runtime.SNAPSHOT_END,
                    expected_table="dbo.FeatureFlags",
                )


class RedactionAndAtomicityTests(unittest.TestCase):
    def test_linked_evidence_root_is_rejected_before_write_or_launch(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            original = runtime._is_link_or_reparse_point

            def mark_root(path: Path) -> bool:
                return path == root or original(path)

            with mock.patch.object(runtime, "_is_link_or_reparse_point", side_effect=mark_root):
                with self.assertRaises(runtime.EvidencePersistenceError):
                    runtime.DurableCommandRunner(root)
                with self.assertRaises(runtime.EvidencePersistenceError):
                    runtime.stage_snapshot_query(root, "dbo.AppConfig")

    def test_streaming_redaction_handles_every_secret_chunk_split(self) -> None:
        secret = fake_secret()
        secret_bytes = secret.encode("utf-8")
        for split in range(1, len(secret_bytes)):
            stream = runtime.SecretRedactor((secret,)).stream()
            retained = stream.feed(b"before:" + secret_bytes[:split])
            retained += stream.feed(secret_bytes[split:] + b":after")
            retained += stream.finish()
            self.assertNotIn(secret_bytes, retained)
            self.assertEqual(retained, b"before:" + runtime.REDACTED_CREDENTIAL.encode() + b":after")

    def test_runner_redacts_split_streams_and_entire_artifact_tree(self) -> None:
        secret = fake_secret()
        payload = ("prefix-" + secret + "-suffix").encode("utf-8")
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            process = FakeProcess(stdout=payload, stderr=payload)
            runner = runtime.DurableCommandRunner(
                root,
                launcher=FixedLauncher(process),
                stream_chunk_size=3,
            )
            outcome = runner.run(
                make_spec(("offline-fake", "redaction")),
                process_environment={},
                secret_values=(secret,),
            )
            self.assertIn(runtime.REDACTED_CREDENTIAL.encode(), outcome.stdout_path.read_bytes())
            self.assertIn(runtime.REDACTED_CREDENTIAL.encode(), outcome.stderr_path.read_bytes())
            for path in root.rglob("*"):
                if path.is_file():
                    self.assertNotIn(secret.encode("utf-8"), path.read_bytes(), str(path))

    def test_secret_in_argv_refuses_launch_and_persists_only_redaction(self) -> None:
        secret = fake_secret()
        launcher = FixedLauncher(FakeProcess())
        with tempfile.TemporaryDirectory() as temporary:
            runner = runtime.DurableCommandRunner(Path(temporary), launcher=launcher)
            with self.assertRaises(runtime.DurableCommandError) as caught:
                runner.run(
                    make_spec(("offline-fake", secret)),
                    process_environment={},
                    secret_values=(secret,),
                )
            self.assertEqual(launcher.calls, [])
            self.assertEqual(caught.exception.outcome.result["failure_classification"], "CREDENTIAL_IN_ARGV")
            self.assertNotIn(secret, caught.exception.outcome.command_path.read_text(encoding="utf-8"))

    def test_sensitive_environment_value_is_automatically_redacted(self) -> None:
        secret = fake_secret()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            runner = runtime.DurableCommandRunner(
                root,
                launcher=FixedLauncher(FakeProcess(stdout=secret.encode("utf-8"))),
                stream_chunk_size=2,
            )
            outcome = runner.run(
                make_spec(
                    ("offline-fake", "env-redaction"),
                    environment_names=("MSSQL_SA_PASSWORD",),
                ),
                process_environment={"MSSQL_SA_PASSWORD": secret},
            )
            self.assertIn(runtime.REDACTED_CREDENTIAL.encode("utf-8"), outcome.stdout_path.read_bytes())
            for path in root.rglob("*"):
                if path.is_file():
                    self.assertNotIn(secret.encode("utf-8"), path.read_bytes(), str(path))

    def test_parser_detail_keys_and_values_are_redacted(self) -> None:
        secret = fake_secret()
        with tempfile.TemporaryDirectory() as temporary:
            runner = runtime.DurableCommandRunner(
                Path(temporary), launcher=FixedLauncher(FakeProcess(stdout=b"text"))
            )
            outcome = runner.run(
                make_spec(("offline-fake", "parser-redaction")),
                process_environment={},
                secret_values=(secret,),
                parser=lambda _stdout, _stderr: runtime.ParserResult(
                    status="PASS",
                    failure_classification="NONE",
                    details={secret: secret},
                ),
            )
            retained = outcome.result_path.read_bytes()
            self.assertNotIn(secret.encode("utf-8"), retained)
            self.assertIn(runtime.REDACTED_CREDENTIAL.encode("utf-8"), retained)

    def test_password_option_prefixes_are_rejected(self) -> None:
        for password_argument in ("-Psecret", "--password=secret"):
            with self.subTest(password_argument=password_argument), self.assertRaises(runtime.RuntimeHarnessError):
                make_spec(("offline-fake", password_argument))

    def test_atomic_interruption_never_replaces_complete_record(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            runner = runtime.DurableCommandRunner(
                Path(temporary), launcher=FixedLauncher(FakeProcess())
            )
            outcome = runner.run(make_spec(("offline-fake", "atomic")), process_environment={})
            target = outcome.result_path
            original = target.read_bytes()
            complete = runtime.AtomicJsonStore.load_complete(target)

            def interrupt(_temporary: Path, _target: Path) -> None:
                raise KeyboardInterrupt("offline interruption")

            store = runtime.AtomicJsonStore(before_replace=interrupt)
            with self.assertRaises(KeyboardInterrupt):
                store.atomic_write_json(target, {"state": "partial"})
            self.assertEqual(target.read_bytes(), original)
            self.assertEqual(runtime.AtomicJsonStore.load_complete(target), complete)

            invalid = Path(temporary) / "invalid" / "result.json"
            invalid.parent.mkdir()
            invalid.write_text('{"state":"not-complete"}\n', encoding="utf-8")
            with self.assertRaises(runtime.EvidencePersistenceError):
                runtime.AtomicJsonStore.load_complete(invalid)

            pending_path = Path(temporary) / "pending" / "result.json"
            pending_record = dict(complete)
            pending_record["record_state"] = "CAPTURE_COMPLETE_PARSE_PENDING"
            pending_record["parser_status"] = "PENDING"
            pending_record["parser_result"] = None
            runtime.AtomicJsonStore().atomic_write_json(pending_path, pending_record)
            with self.assertRaises(runtime.EvidencePersistenceError):
                runtime.AtomicJsonStore.load_complete(pending_path)

    def test_complete_result_loader_binds_directory_companions_and_sizes(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            runner = runtime.DurableCommandRunner(
                Path(temporary), launcher=FixedLauncher(FakeProcess(stdout=b"stdout", stderr=b"stderr"))
            )
            outcome = runner.run(make_spec(("offline-fake", "complete-load")), process_environment={})
            complete = runtime.AtomicJsonStore.load_complete(outcome.result_path)

            transplanted = Path(temporary) / "commands" / "cmd-999999-00000000000000000000000000000000"
            transplanted.mkdir()
            shutil.copy2(outcome.result_path, transplanted / "result.json")
            with self.assertRaises(runtime.EvidencePersistenceError):
                runtime.AtomicJsonStore.load_complete(transplanted / "result.json")

            outcome.stdout_path.write_bytes(b"changed-size")
            with self.assertRaises(runtime.EvidencePersistenceError):
                runtime.AtomicJsonStore.load_complete(outcome.result_path)

    def test_complete_loader_rejects_cross_record_live_mode_claims(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            store = runtime.AtomicJsonStore()
            runner = runtime.DurableCommandRunner(
                Path(temporary), launcher=FixedLauncher(FakeProcess())
            )
            outcome = runner.run(make_spec(("offline-fake", "mode-mismatch")), process_environment={})
            forged_live = strict_load(outcome.result_path)
            forged_live["evidence_mode"] = "LIVE_DISPOSABLE_SQLSERVER"
            forged_live["live_execution_observed"] = True
            runtime.validate_runtime_record(forged_live)
            store.atomic_write_json(outcome.result_path, forged_live)
            with self.assertRaises(runtime.EvidencePersistenceError):
                runtime.AtomicJsonStore.load_complete(outcome.result_path)

        with tempfile.TemporaryDirectory() as temporary:
            runner = runtime.DurableCommandRunner(
                Path(temporary), launcher=FixedLauncher(error=OSError("offline launch failure"))
            )
            with self.assertRaises(runtime.DurableCommandError) as caught:
                runner.run(make_spec(("offline-fake", "failed-mode-mismatch")), process_environment={})
            outcome = caught.exception.outcome
            forged_live_failure = strict_load(outcome.result_path)
            forged_live_failure["evidence_mode"] = "LIVE_DISPOSABLE_SQLSERVER"
            forged_live_failure["live_execution_observed"] = False
            runtime.validate_runtime_record(forged_live_failure)
            store = runtime.AtomicJsonStore()
            store.atomic_write_json(outcome.result_path, forged_live_failure)
            with self.assertRaises(runtime.EvidencePersistenceError):
                runtime.AtomicJsonStore.load_complete(outcome.result_path)

    def test_complete_loader_rejects_linked_record_or_companion(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            runner = runtime.DurableCommandRunner(
                Path(temporary), launcher=FixedLauncher(FakeProcess(stdout=b"stdout"))
            )
            outcome = runner.run(make_spec(("offline-fake", "linked-load")), process_environment={})
            original_detector = runtime._is_link_or_reparse_point

            def detect_result_as_link(candidate: Path) -> bool:
                return candidate == outcome.result_path or original_detector(candidate)

            with mock.patch.object(runtime, "_is_link_or_reparse_point", side_effect=detect_result_as_link):
                with self.assertRaises(runtime.EvidencePersistenceError):
                    runtime.AtomicJsonStore.load_complete(outcome.result_path)

    def test_atomic_json_rejects_nonfinite_numbers(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "result.json"
            with self.assertRaises(runtime.EvidencePersistenceError):
                runtime.AtomicJsonStore().atomic_write_json(target, {"bad": float("nan")})
            self.assertFalse(target.exists())


class CanonicalizationAndQueryTests(unittest.TestCase):
    def test_canonicalization_preserves_row_order_and_json_types(self) -> None:
        rows = [
            {"z": None, "a": True, "n": 3, "s": "é"},
            {"n": 4, "a": False, "z": None, "s": "two"},
        ]
        expected = '[{"a":true,"n":3,"s":"é","z":null},{"a":false,"n":4,"s":"two","z":null}]'.encode("utf-8")
        self.assertEqual(runtime.canonicalize_rows(rows), expected)
        reordered_keys = [dict(reversed(list(row.items()))) for row in rows]
        self.assertEqual(runtime.canonical_sha256(rows), runtime.canonical_sha256(reordered_keys))
        self.assertNotEqual(runtime.canonical_sha256(rows), runtime.canonical_sha256(list(reversed(rows))))

    def test_canonicalization_rejects_bad_shape_and_nonfinite_values(self) -> None:
        with self.assertRaises(runtime.SnapshotParseError) as shape:
            runtime.canonicalize_rows([1])  # type: ignore[list-item]
        self.assertEqual(shape.exception.classification, "SNAPSHOT_SHAPE_INVALID")
        with self.assertRaises(runtime.SnapshotParseError) as nonfinite:
            runtime.canonicalize_rows([{"value": float("inf")}])
        self.assertEqual(nonfinite.exception.classification, "SNAPSHOT_CANONICALIZATION_INVALID")

    def test_table_catalog_is_exact(self) -> None:
        observed = {
            name: (definition.columns, definition.key_columns)
            for name, definition in runtime.TABLE_CATALOG.items()
        }
        self.assertEqual(observed, EXPECTED_TABLE_CATALOG)

    def test_fixed_snapshot_queries_are_explicit_and_deterministic(self) -> None:
        for table_name, definition in runtime.TABLE_CATALOG.items():
            first = runtime.generate_snapshot_query(table_name)
            second = runtime.generate_snapshot_query(table_name)
            self.assertEqual(first, second)
            self.assertNotIn("SELECT *", first.upper())
            self.assertEqual(first.count(runtime.SNAPSHOT_BEGIN), 1)
            self.assertEqual(first.count(runtime.SNAPSHOT_END), 1)
            self.assertIn("DECLARE @snapshot nvarchar(max)", first)
            self.assertIn("FOR JSON PATH, INCLUDE_NULL_VALUES", first)
            self.assertIn(
                "SELECT " + ", ".join(f"[{column}]" for column in definition.columns),
                first,
            )
            self.assertIn(
                "ORDER BY " + ", ".join(f"[{column}]" for column in definition.key_columns),
                first,
            )
        with self.assertRaises(runtime.CorpusBoundaryError):
            runtime.generate_snapshot_query("dbo.NotApproved")

    def test_materialized_query_is_command_local_and_hash_bound(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            command_directory = Path(temporary) / "command"
            command_directory.mkdir()
            identity = runtime.materialize_snapshot_query(command_directory, "dbo.AppConfig")
            query_path = command_directory / "query.sql"
            self.assertTrue(query_path.is_file())
            self.assertEqual(identity.source_kind, "GENERATED_FILE")
            self.assertEqual(identity.path, "query.sql")
            self.assertEqual(identity.sha256, runtime.sha256_bytes(query_path.read_bytes()))
            self.assertEqual(query_path.read_text(encoding="utf-8"), runtime.generate_snapshot_query("dbo.AppConfig"))


class EvidenceBuilderTests(unittest.TestCase):
    COMMAND_ID = "cmd-000001-" + ("a" * 32)

    def test_snapshot_state_is_hash_bound_and_keeps_metadata_separate(self) -> None:
        table_name = "dbo.FeatureFlags"
        query_sha256 = runtime.sha256_bytes(runtime.generate_snapshot_query(table_name).encode("utf-8"))
        rows = [{"FeatureFlagId": 1, "FeatureKey": "alpha", "IsEnabled": True}]
        record = runtime.build_snapshot_state_record(
            case_id="case_01",
            capture_phase="PRE_STATE",
            table_name=table_name,
            rows=rows,
            query_sha256=query_sha256,
            command_id=self.COMMAND_ID,
            source_stdout_path=f"commands/{self.COMMAND_ID}/stdout.txt",
            captured_at="2026-08-30T12:34:56.789Z",
        )
        self.assertEqual(record["row_count"], 1)
        self.assertEqual(record["canonical_json_sha256"], runtime.canonical_sha256(rows))
        self.assertFalse(record["live_sql_server_observation"])
        self.assertIsNone(record["sql_server_version"])
        self.assertNotIn("stdout", record)
        self.assertNotIn("stderr", record)

    def test_snapshot_state_rejects_case_table_columns_and_query_drift(self) -> None:
        query_sha256 = runtime.sha256_bytes(runtime.generate_snapshot_query("dbo.FeatureFlags").encode("utf-8"))
        base = {
            "case_id": "case_01",
            "capture_phase": "PRE_STATE",
            "table_name": "dbo.FeatureFlags",
            "rows": [{"FeatureFlagId": 1, "FeatureKey": "alpha", "IsEnabled": True}],
            "query_sha256": query_sha256,
            "command_id": self.COMMAND_ID,
            "source_stdout_path": f"commands/{self.COMMAND_ID}/stdout.txt",
        }
        for change in (
            {"table_name": "dbo.AppConfig"},
            {"query_sha256": "0" * 64},
            {"rows": [{"FeatureFlagId": 1}]},
            {"rows": [{"FeatureFlagId": "1", "FeatureKey": "alpha", "IsEnabled": 1}]},
            {"rows": [
                {"FeatureFlagId": 2, "FeatureKey": "beta", "IsEnabled": False},
                {"FeatureFlagId": 1, "FeatureKey": "alpha", "IsEnabled": True},
            ]},
            {"source_stdout_path": "commands/not-the-command/stdout.txt"},
            {"evidence_mode": "LIVE_DISPOSABLE_SQLSERVER", "sql_server_version": "synthetic"},
        ):
            with self.subTest(change=change), self.assertRaises(runtime.RuntimeHarnessError):
                runtime.build_snapshot_state_record(**{**base, **change})

    def test_sqlcmd_identity_uses_retained_content_not_filename(self) -> None:
        help_output = (
            b"Microsoft (R) SQL Server Command Line Tool\n"
            b"Version 18.0\n"
            b"-S -U -d -C -b -r[0|1] -l -t -h -w -y -i\n"
        )
        record = runtime.build_sqlcmd_identity_record(
            probe_output=help_output,
            probe_command_id=self.COMMAND_ID,
            probe_output_path=f"commands/{self.COMMAND_ID}/stdout.txt",
            captured_at="2026-08-30T12:34:56.789Z",
        )
        self.assertEqual(record["executable_path"], runtime.FUTURE_SQLCMD_PATH)
        self.assertEqual(record["variant"], "ODBC")
        self.assertTrue(all(record["supported_options"].values()))
        self.assertEqual(record["probe_output_sha256"], runtime.sha256_bytes(help_output))
        self.assertEqual(record["version_evidence_source"], "COMPLETE_HELP_OUTPUT")
        with self.assertRaises(runtime.RuntimeHarnessError):
            runtime.require_sqlcmd_identity_ready(record)
        with self.assertRaises(runtime.RuntimeHarnessError):
            runtime.build_sqlcmd_identity_record(
                probe_output=help_output,
                probe_command_id=self.COMMAND_ID,
                probe_output_path=f"commands/{self.COMMAND_ID}/stdout.txt",
                evidence_mode="LIVE_DISPOSABLE_SQLSERVER",
            )

        weak_r_help = help_output.replace(b"-r[0|1]", b"-r")
        weak_r_record = runtime.build_sqlcmd_identity_record(
            probe_output=weak_r_help,
            probe_command_id=self.COMMAND_ID,
            probe_output_path=f"commands/{self.COMMAND_ID}/stdout.txt",
        )
        self.assertFalse(weak_r_record["supported_options"]["stderr_routing_r1"])

        go_help = (
            b"go-sqlcmd\nVersion 1.8\n"
            b"-S -U -d -C -b -r[0|1] -l -t -h -w -y -i\n"
        )
        go_record = runtime.build_sqlcmd_identity_record(
            probe_output=go_help,
            probe_command_id=self.COMMAND_ID,
            probe_output_path=f"commands/{self.COMMAND_ID}/stdout.txt",
        )
        self.assertEqual(go_record["variant"], "GO")
        simulated_live = {
            **go_record,
            "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
            "live_probe_observation": True,
            "probe_status": "OBSERVED",
        }
        with self.assertRaises(runtime.RuntimeHarnessError):
            runtime.require_sqlcmd_identity_ready(simulated_live)


class FutureCommandFactoryTests(unittest.TestCase):
    def test_future_docker_child_environment_is_fixed_and_provider_key_free(self) -> None:
        secret = fake_secret()
        parent = {
            "Path": "synthetic-path",
            "PATHEXT": ".EXE",
            "SystemRoot": "synthetic-system-root",
            "USERPROFILE": "synthetic-user-profile",
            "TEMP": "synthetic-temp",
            "OPENAI_API_KEY": "must-not-pass",
            "ANTHROPIC_API_KEY": "must-not-pass",
            "DOCKER_HOST": "must-not-pass",
            "DOCKER_CONTEXT": "must-not-pass",
        }
        child = runtime.build_future_docker_child_environment(parent, sa_password=secret)
        self.assertEqual(
            set(child),
            {"PATH", "PATHEXT", "SYSTEMROOT", "USERPROFILE", "TEMP", "ACCEPT_EULA", "MSSQL_PID", "MSSQL_SA_PASSWORD"},
        )
        self.assertTrue(child["MSSQL_SA_PASSWORD"])
        self.assertFalse({"OPENAI_API_KEY", "ANTHROPIC_API_KEY", "DOCKER_HOST", "DOCKER_CONTEXT"} & set(child))

    def test_sqlcmd_snapshot_options_and_argv_are_exact(self) -> None:
        expected_options = (
            "-S", "tcp:127.0.0.1,1433",
            "-U", "sa",
            "-d", "ProdGuardValidation",
            "-C", "-b", "-r1",
            "-l", "15",
            "-t", "30",
            "-h", "-1",
            "-w", "65535",
            "-y", "0",
        )
        self.assertEqual(runtime.FutureCommandFactory.SQLCMD_SNAPSHOT_OPTIONS, expected_options)
        expected = (
            "docker", "--context", runtime.FUTURE_DOCKER_CONTEXT,
            "exec", runtime.FUTURE_CONTAINER_NAME,
            "bash", "-c",
            'test -n "${MSSQL_SA_PASSWORD:-}" && test "${#MSSQL_SA_PASSWORD}" -ge 32 || exit 97; export SQLCMDPASSWORD="$MSSQL_SA_PASSWORD"; exec "$@"',
            "prodguard-sqlcmd", runtime.FUTURE_SQLCMD_PATH,
            *expected_options,
            "-i", f"{runtime.FUTURE_CONTAINER_ROOT}/queries/dbo_FeatureFlags.sql",
        )
        argv = runtime.FutureCommandFactory.sqlcmd_snapshot_argv("dbo.FeatureFlags")
        self.assertEqual(argv, expected)
        for prohibited in ("-P", "--password", "-W", "-Y", "-Q"):
            self.assertNotIn(prohibited, argv)
        self.assertEqual(argv.count("-y"), 1)
        self.assertEqual(argv[argv.index("-y") + 1], "0")
        with self.assertRaises(runtime.RuntimeHarnessError):
            runtime.FutureCommandFactory.sqlcmd_snapshot_argv("dbo.NotApproved")

    def test_snapshot_command_spec_binds_query_table_context_container_and_input(self) -> None:
        spec = runtime.FutureCommandFactory.snapshot_command_spec("case_01", "dbo.FeatureFlags")
        self.assertEqual(spec.argv, runtime.FutureCommandFactory.sqlcmd_snapshot_argv("dbo.FeatureFlags"))
        self.assertEqual(spec.query.text, runtime.generate_snapshot_query("dbo.FeatureFlags"))
        self.assertEqual(spec.query.sha256, runtime.sha256_bytes(spec.query_material))
        self.assertEqual(spec.query.path, "query.sql")
        self.assertEqual(
            spec.environment_names,
            runtime.FutureCommandFactory.BASE_DOCKER_ENVIRONMENT_NAMES,
        )

        for index, replacement in (
            (2, "wrong-context"),
            (4, "wrong-container"),
            (len(spec.argv) - 1, f"{runtime.FUTURE_CONTAINER_ROOT}/queries/dbo_AppConfig.sql"),
        ):
            changed = list(spec.argv)
            changed[index] = replacement
            with self.subTest(index=index), self.assertRaises(runtime.RuntimeHarnessError):
                replace(spec, argv=tuple(changed))

        for change in (
            {"environment_names": ("CLIENT_PRIVATE_ID",)},
            {"timeout_seconds": 44},
            {"working_directory": "<TEMPORARY_TEST_DIRECTORY>"},
        ):
            with self.subTest(change=change), self.assertRaises(runtime.RuntimeHarnessError):
                replace(spec, **change)

        with self.assertRaises(runtime.RuntimeHarnessError):
            runtime.CommandSpec(
                logical_operation="arbitrary-docker",
                argv=("docker", "--context", runtime.FUTURE_DOCKER_CONTEXT, "ps"),
                executable_identity="docker",
                query=runtime.QueryIdentity(purpose="NONE"),
                expected_output_type="TEXT",
                timeout_seconds=5,
            )

    def test_future_container_argv_is_fixed_isolated_and_passwordless(self) -> None:
        argv = runtime.FutureCommandFactory.docker_run_argv()
        self.assertEqual(
            argv[0:5],
            ("docker", "--context", runtime.FUTURE_DOCKER_CONTEXT, "run", "--detach"),
        )
        self.assertEqual(argv[-1], runtime.FUTURE_SQL_SERVER_IMAGE)
        self.assertEqual(argv[argv.index("--network") + 1], "none")
        self.assertEqual(argv[argv.index("--restart") + 1], "no")
        self.assertNotIn("-p", argv)
        self.assertNotIn("--publish", argv)
        self.assertNotIn("-v", argv)
        self.assertNotIn("--volume", argv)
        self.assertNotIn("--mount", argv)
        self.assertNotIn("-P", argv)
        self.assertIn("MSSQL_SA_PASSWORD", argv)
        self.assertEqual(
            runtime.FutureCommandFactory.sqlcmd_help_argv(),
            (
                "docker", "--context", runtime.FUTURE_DOCKER_CONTEXT,
                "exec", runtime.FUTURE_CONTAINER_NAME, runtime.FUTURE_SQLCMD_PATH, "-?",
            ),
        )

    def test_future_query_staging_and_docker_cp_are_fixed(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            evidence_root = Path(temporary)
            staged = runtime.stage_snapshot_query(evidence_root, "dbo.AppConfig")
            self.assertEqual(staged.parent, evidence_root.resolve() / "snapshot_queries")
            self.assertEqual(staged.read_text(encoding="utf-8"), runtime.generate_snapshot_query("dbo.AppConfig"))
            self.assertEqual(
                runtime.FutureCommandFactory.docker_cp_snapshot_argv(evidence_root, "dbo.AppConfig"),
                (
                    "docker",
                    "--context",
                    runtime.FUTURE_DOCKER_CONTEXT,
                    "cp",
                    str(staged),
                    f"{runtime.FUTURE_CONTAINER_NAME}:{runtime.FUTURE_CONTAINER_ROOT}/queries/dbo_AppConfig.sql",
                ),
            )
            self.assertEqual(
                runtime.FutureCommandFactory.prepare_query_directory_argv(),
                (
                    "docker",
                    "--context",
                    runtime.FUTURE_DOCKER_CONTEXT,
                    "exec",
                    runtime.FUTURE_CONTAINER_NAME,
                    "mkdir",
                    "-p",
                    f"{runtime.FUTURE_CONTAINER_ROOT}/queries",
                ),
            )
            copy_spec = runtime.FutureCommandFactory.docker_cp_snapshot_spec(
                evidence_root,
                "case_12",
                "dbo.AppConfig",
            )
            self.assertEqual(copy_spec.argv, runtime.FutureCommandFactory.docker_cp_snapshot_argv(evidence_root, "dbo.AppConfig"))
            self.assertEqual(copy_spec.query.path, "snapshot_queries/dbo_AppConfig.sql")
            self.assertEqual(copy_spec.query.text, runtime.generate_snapshot_query("dbo.AppConfig"))
            self.assertEqual(copy_spec.query.sha256, runtime.sha256_bytes(staged.read_bytes()))

            changed_destination = list(copy_spec.argv)
            changed_destination[-1] = f"{runtime.FUTURE_CONTAINER_NAME}:{runtime.FUTURE_CONTAINER_ROOT}/queries/dbo_FeatureFlags.sql"
            with self.assertRaises(runtime.RuntimeHarnessError):
                replace(copy_spec, argv=tuple(changed_destination))

    def test_all_fixed_docker_specs_cross_offline_runner_with_safe_environment(self) -> None:
        base_environment = {
            "PATH": "synthetic-path",
            "SYSTEMROOT": "synthetic-system-root",
            "USERPROFILE": "synthetic-user-profile",
        }
        start_environment = {
            **base_environment,
            "ACCEPT_EULA": "Y",
            "MSSQL_PID": "Developer",
            "MSSQL_SA_PASSWORD": fake_secret(),
        }
        with tempfile.TemporaryDirectory() as temporary:
            evidence_root = Path(temporary)
            runtime.stage_snapshot_query(evidence_root, "dbo.FeatureFlags")
            specs_and_environments = (
                (runtime.FutureCommandFactory.container_start_spec(start_environment.keys()), start_environment),
                (runtime.FutureCommandFactory.sqlcmd_identity_spec(base_environment.keys()), base_environment),
                (runtime.FutureCommandFactory.prepare_query_directory_spec(base_environment.keys()), base_environment),
                (
                    runtime.FutureCommandFactory.docker_cp_snapshot_spec(
                        evidence_root,
                        "case_01",
                        "dbo.FeatureFlags",
                        base_environment.keys(),
                    ),
                    base_environment,
                ),
                (
                    runtime.FutureCommandFactory.snapshot_command_spec(
                        "case_01",
                        "dbo.FeatureFlags",
                        base_environment.keys(),
                    ),
                    base_environment,
                ),
            )
            launcher = FixedLauncher(FakeProcess())
            runner = runtime.DurableCommandRunner(evidence_root, launcher=launcher)
            for spec, environment in specs_and_environments:
                with self.subTest(operation=spec.logical_operation), self.assertRaises(runtime.DurableCommandError) as caught:
                    runner.run(spec, process_environment=environment)
                self.assertEqual(caught.exception.outcome.result["failure_classification"], "OFFLINE_EXECUTABLE_REFUSED")
                self.assertEqual(runtime.AtomicJsonStore.load_complete(caught.exception.outcome.command_path)["logical_operation"], spec.logical_operation)
                self.assertEqual(runtime.AtomicJsonStore.load_complete(caught.exception.outcome.result_path)["record_state"], "FINAL")
            self.assertEqual(launcher.calls, [])


class FixedCorpusBoundaryTests(unittest.TestCase):
    def test_manifest_selects_exact_nine_and_contract_tables_match(self) -> None:
        cases = runtime.FixedCorpusCatalog.load_fixed()
        self.assertEqual(tuple(case.case_id for case in cases), EXPECTED_PENDING)
        self.assertEqual(tuple(case.ordinal for case in cases), (1, 2, 6, 7, 8, 9, 10, 11, 12))
        for case in cases:
            for path in (
                case.script_path,
                case.contract_path,
                case.seed_path,
                case.ground_truth_path,
                case.schema_path,
            ):
                self.assertTrue(path.is_file())
                self.assertFalse(path.is_symlink())
                path.resolve().relative_to(runtime.DRAFT_ROOT)
            contract = runtime.read_strict_json(case.contract_path)
            self.assertEqual(tuple(contract["scope"]["target_tables"]), EXPECTED_CASE_TABLES[case.case_id])

    def test_absolute_traversal_drive_and_missing_paths_are_rejected(self) -> None:
        rejected = (
            str((runtime.DRAFT_ROOT / "manifest.yaml").resolve()),
            "../outside.sql",
            "evals/draft/../outside.sql",
            "C:drive-relative.sql",
            "evals/draft/cases/not-present.sql",
        )
        for value in rejected:
            with self.subTest(value=value):
                with self.assertRaises(runtime.CorpusBoundaryError):
                    runtime.FixedCorpusCatalog.resolve_draft_path(value)

    def _temporary_corpus(self) -> tuple[tempfile.TemporaryDirectory[str], Path, Path]:
        holder: tempfile.TemporaryDirectory[str] = tempfile.TemporaryDirectory()
        repo_root = Path(holder.name)
        draft_root = repo_root / "evals" / "draft"
        shutil.copytree(runtime.DRAFT_ROOT, draft_root)
        return holder, repo_root, draft_root

    def _catalog_patches(self, repo_root: Path, draft_root: Path) -> object:
        return mock.patch.multiple(
            runtime,
            REPO_ROOT=repo_root,
            DRAFT_ROOT=draft_root.resolve(),
            MANIFEST_PATH=draft_root / "manifest.yaml",
            SCRIPT_PATH=(draft_root / "validation" / "validate_runtime.py").resolve(),
        )

    def test_manifest_pending_set_drift_is_rejected(self) -> None:
        holder, repo_root, draft_root = self._temporary_corpus()
        try:
            manifest_path = draft_root / "manifest.yaml"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            next(item for item in manifest["cases"] if item["case_id"] == "case_12")["execution_validation"] = "NOT_REQUIRED"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self._catalog_patches(repo_root, draft_root):
                with self.assertRaises(runtime.CorpusBoundaryError):
                    runtime.FixedCorpusCatalog.load_fixed()
        finally:
            holder.cleanup()

    def test_fixed_corpus_content_drift_is_rejected(self) -> None:
        holder, repo_root, draft_root = self._temporary_corpus()
        try:
            script_path = draft_root / "cases" / "case_01.sql"
            script_path.write_text(
                script_path.read_text(encoding="utf-8") + "\n-- offline integrity mutation\n",
                encoding="utf-8",
            )
            with self._catalog_patches(repo_root, draft_root):
                with self.assertRaises(runtime.CorpusBoundaryError):
                    runtime.FixedCorpusCatalog.load_fixed()
        finally:
            holder.cleanup()

    def test_case_path_identity_mismatch_is_rejected(self) -> None:
        holder, repo_root, draft_root = self._temporary_corpus()
        try:
            manifest_path = draft_root / "manifest.yaml"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            next(item for item in manifest["cases"] if item["case_id"] == "case_01")["script_path"] = "evals/draft/cases/case_02.sql"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self._catalog_patches(repo_root, draft_root):
                with self.assertRaises(runtime.CorpusBoundaryError):
                    runtime.FixedCorpusCatalog.load_fixed()
        finally:
            holder.cleanup()

    def test_contract_target_table_drift_is_rejected(self) -> None:
        holder, repo_root, draft_root = self._temporary_corpus()
        try:
            contract_path = draft_root / "contracts" / "case_01.yaml"
            contract = json.loads(contract_path.read_text(encoding="utf-8"))
            contract["scope"]["target_tables"] = ["dbo.WorkQueue"]
            contract_path.write_text(json.dumps(contract), encoding="utf-8")
            with self._catalog_patches(repo_root, draft_root):
                with self.assertRaises(runtime.CorpusBoundaryError):
                    runtime.FixedCorpusCatalog.load_fixed()
        finally:
            holder.cleanup()

    def test_symlinked_ancestor_is_rejected(self) -> None:
        holder, repo_root, draft_root = self._temporary_corpus()
        original = Path.is_symlink

        def mark_cases_as_symlink(path: Path) -> bool:
            if path == draft_root / "cases":
                return True
            return original(path)

        try:
            with self._catalog_patches(repo_root, draft_root), mock.patch.object(Path, "is_symlink", mark_cases_as_symlink):
                with self.assertRaises(runtime.CorpusBoundaryError):
                    runtime.FixedCorpusCatalog.resolve_draft_path("evals/draft/cases/case_01.sql")
        finally:
            holder.cleanup()


class OfflineEntrypointTests(unittest.TestCase):
    def test_main_refuses_live_execution_and_never_calls_launcher(self) -> None:
        output = io.StringIO()
        with mock.patch.object(sys, "argv", [str(HARNESS_PATH)]), mock.patch.object(
            runtime.SubprocessLauncher,
            "popen",
            side_effect=AssertionError("offline main attempted a process"),
        ), redirect_stdout(output):
            exit_code = runtime.main()
        rendered = output.getvalue()
        self.assertEqual(exit_code, 0)
        self.assertIn("RUNTIME_HARNESS_MODE: R4A_OFFLINE_ONLY", rendered)
        self.assertIn("LIVE_SQL_EXECUTION: REFUSED_REQUIRES_SEPARATE_HUMAN_AUTHORIZATION", rendered)
        self.assertIn("DOCKER_SQL_SQLCMD_API_EXECUTION: NOT_INVOKED", rendered)

    def test_extra_argument_is_refused(self) -> None:
        output = io.StringIO()
        with mock.patch.object(sys, "argv", [str(HARNESS_PATH), "--live"]), redirect_stdout(output):
            exit_code = runtime.main()
        self.assertEqual(exit_code, 2)
        self.assertIn("validate_runtime.py accepts no arguments", output.getvalue())

    def test_child_entrypoint_uses_only_repository_python_and_ignores_live_env_hint(self) -> None:
        environment = dict(os.environ)
        environment["PYTHONDONTWRITEBYTECODE"] = "1"
        environment["PRODGUARD_TEST_LIVE_HINT"] = "1"
        completed = subprocess.run(
            [sys.executable, "-B", str(HARNESS_PATH)],
            cwd=runtime.REPO_ROOT,
            env=environment,
            shell=False,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="strict",
            timeout=30,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("LIVE_SQL_EXECUTION: REFUSED_REQUIRES_SEPARATE_HUMAN_AUTHORIZATION", completed.stdout)
        self.assertIn("DOCKER_SQL_SQLCMD_API_EXECUTION: NOT_INVOKED", completed.stdout)


class RuntimeEvidenceSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        cls.validator = Draft7Validator(cls.schema, format_checker=FormatChecker())

    def assert_valid(self, record: dict[str, object]) -> None:
        errors = sorted(self.validator.iter_errors(record), key=lambda error: list(error.absolute_path))
        self.assertEqual([], [f"{'/'.join(map(str, error.absolute_path))}: {error.message}" for error in errors])

    def assert_invalid(self, record: dict[str, object]) -> None:
        self.assertTrue(list(self.validator.iter_errors(record)), "Record unexpectedly passed runtime evidence schema")

    @staticmethod
    def timestamp() -> str:
        return "2026-08-30T12:34:56.789Z"

    @staticmethod
    def command_id() -> str:
        return "cmd-000001-" + uuid.uuid4().hex

    def command_record(self) -> dict[str, object]:
        return {
            "schema_version": "1.0",
            "artifact_type": "COMMAND",
            "record_state": "READY_TO_LAUNCH",
            "evidence_mode": "OFFLINE_TEST",
            "live_execution_authorized": False,
            "command_id": self.command_id(),
            "logical_operation": "offline-test",
            "case_id": "case_01",
            "snapshot_table": None,
            "query_identity": {
                "applicability": "NOT_APPLICABLE",
                "purpose": "OFFLINE_TEST",
                "source_kind": "NONE",
                "query_text": None,
                "query_file_path": None,
                "query_sha256": None,
            },
            "sanitized_argv": ["<REPOSITORY_PYTHON>", "-B"],
            "executable": {"identity": "TEST_FAKE", "path": "<REPOSITORY_PYTHON>", "variant": "TEST_FAKE"},
            "environment_variable_names": [],
            "working_directory": "<TEMPORARY_TEST_DIRECTORY>",
            "started_at": self.timestamp(),
            "expected_output_type": "TEXT",
            "timeout_ms": 1000,
            "credential_redaction_applied": True,
            "sensitive_values_retained": False,
        }

    def result_record(self) -> dict[str, object]:
        command_id = self.command_id()
        return {
            "schema_version": "1.0",
            "artifact_type": "RESULT",
            "record_state": "FINAL",
            "evidence_mode": "OFFLINE_TEST",
            "live_execution_observed": False,
            "command_id": command_id,
            "process_launched": True,
            "exit_code": 0,
            "finished_at": self.timestamp(),
            "elapsed_ms": 1,
            "timed_out": False,
            "termination": "EXITED",
            "stdout_path": f"commands/{command_id}/stdout.txt",
            "stderr_path": f"commands/{command_id}/stderr.txt",
            "stdout_byte_count": 0,
            "stderr_byte_count": 0,
            "parser_status": "NOT_APPLICABLE",
            "parser_result": None,
            "failure_classification": "NONE",
            "launch_exception": None,
            "credential_redaction_applied": True,
            "sensitive_values_retained": False,
        }

    def snapshot_record(self) -> dict[str, object]:
        rows: list[dict[str, object]] = []
        command_id = self.command_id()
        return {
            "schema_version": "1.0",
            "artifact_type": "SNAPSHOT_STATE",
            "evidence_mode": "OFFLINE_TEST",
            "live_sql_server_observation": False,
            "case_id": "case_01",
            "capture_phase": "PRE_STATE",
            "table_name": "dbo.FeatureFlags",
            "ordered_columns": ["FeatureFlagId", "FeatureKey", "IsEnabled"],
            "stable_key_columns": ["FeatureFlagId"],
            "row_count": 0,
            "rows": rows,
            "canonicalization": {
                "encoding": "UTF-8",
                "array_order": "DATABASE_STABLE_KEY_ORDER",
                "object_key_order": "LEXICOGRAPHIC",
                "separators": [",", ":"],
                "preserve_json_types": True,
            },
            "canonical_json_sha256": runtime.canonical_sha256(rows),
            "query_sha256": runtime.sha256_bytes(runtime.generate_snapshot_query("dbo.FeatureFlags").encode("utf-8")),
            "command_id": command_id,
            "source_stdout_path": f"commands/{command_id}/stdout.txt",
            "sql_server_version": None,
            "captured_at": self.timestamp(),
        }

    def identity_record(self) -> dict[str, object]:
        command_id = self.command_id()
        options = {
            "server_S": True,
            "user_U": True,
            "database_d": True,
            "trust_certificate_C": True,
            "abort_on_error_b": True,
            "stderr_routing_r1": True,
            "login_timeout_l": True,
            "query_timeout_t": True,
            "headers_h": True,
            "width_w": True,
            "variable_width_y": True,
            "input_file_i": True,
        }
        return {
            "schema_version": "1.0",
            "artifact_type": "SQLCMD_IDENTITY",
            "evidence_mode": "OFFLINE_TEST",
            "live_probe_observation": False,
            "probe_status": "SIMULATED",
            "executable_path": runtime.FUTURE_SQLCMD_PATH,
            "variant": "ODBC",
            "probe_command_id": command_id,
            "probe_output_path": f"commands/{command_id}/stdout.txt",
            "probe_output_sha256": "1" * 64,
            "version_evidence_source": "COMPLETE_HELP_OUTPUT",
            "supported_options": options,
            "password_argument_used": False,
            "trim_and_variable_width_combined": False,
            "captured_at": self.timestamp(),
        }

    def test_schema_is_valid_draft7(self) -> None:
        Draft7Validator.check_schema(self.schema)

    def test_runtime_validation_enforces_timestamp_format(self) -> None:
        command = self.command_record()
        command["started_at"] = "2026-99-99T99:99:99Z"
        with self.assertRaises(runtime.EvidencePersistenceError):
            runtime.validate_runtime_record(command)

    def test_schema_rejects_password_forms_provider_env_and_mismatched_executable(self) -> None:
        for password_form in ("-Psecret", "--password=secret"):
            command = self.command_record()
            command["sanitized_argv"] = ["<REPOSITORY_PYTHON>", password_form]
            self.assert_invalid(command)
        for environment_name in ("openai_api_key", "Anthropic_Api_Key", "AUTHORIZATION", "BAD(NAME)"):
            command = self.command_record()
            command["environment_variable_names"] = [environment_name]
            self.assert_invalid(command)
        command = self.command_record()
        command["executable"] = {"identity": "DOCKER", "path": "not-docker", "variant": "TEST_FAKE"}
        self.assert_invalid(command)

    def test_each_offline_record_shape_has_a_valid_example(self) -> None:
        for record in (
            self.command_record(),
            self.result_record(),
            self.snapshot_record(),
            self.identity_record(),
        ):
            with self.subTest(artifact_type=record["artifact_type"]):
                self.assert_valid(record)

    def test_offline_records_cannot_claim_live_observations(self) -> None:
        command = self.command_record()
        command["live_execution_authorized"] = True
        self.assert_invalid(command)

        result = self.result_record()
        result["live_execution_observed"] = True
        self.assert_invalid(result)

        snapshot = self.snapshot_record()
        snapshot["live_sql_server_observation"] = True
        snapshot["sql_server_version"] = "synthetic-version"
        self.assert_invalid(snapshot)

        identity = self.identity_record()
        identity["live_probe_observation"] = True
        identity["probe_status"] = "OBSERVED"
        self.assert_invalid(identity)

    def test_live_result_observation_matches_process_launch_state(self) -> None:
        launched = self.result_record()
        launched["evidence_mode"] = "LIVE_DISPOSABLE_SQLSERVER"
        launched["live_execution_observed"] = False
        self.assert_invalid(launched)
        launched["live_execution_observed"] = True
        self.assert_valid(launched)
        runtime.validate_runtime_record(launched)

        launch_failed = self.result_record()
        launch_failed.update(
            {
                "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
                "live_execution_observed": False,
                "process_launched": False,
                "exit_code": None,
                "termination": "LAUNCH_FAILED",
                "failure_classification": "PROCESS_LAUNCH_EXCEPTION",
                "launch_exception": {
                    "exception_type": "OSError",
                    "sanitized_message": "Live process launch failed.",
                },
            }
        )
        self.assert_valid(launch_failed)
        runtime.validate_runtime_record(launch_failed)

    def test_runner_emitted_command_and_result_conform_to_runtime_schema(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            runner = runtime.DurableCommandRunner(
                Path(temporary), launcher=FixedLauncher(FakeProcess())
            )
            outcome = runner.run(make_spec(("offline-fake", "schema")), process_environment={})
            self.assert_valid(strict_load(outcome.command_path))
            self.assert_valid(strict_load(outcome.result_path))


if __name__ == "__main__":
    unittest.main()
