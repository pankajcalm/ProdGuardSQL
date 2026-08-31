"""Offline tests for the Phase R4C durable runtime-evidence harness.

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


def snapshot_envelope_from_json(
    payload: str,
    *,
    lowercase: bool = False,
    wrap_at: tuple[int, ...] = (),
    newline: str = "\n",
) -> str:
    rendered = payload.encode("utf-16-le").hex()
    if not lowercase:
        rendered = rendered.upper()
    for position in sorted(wrap_at, reverse=True):
        rendered = rendered[:position] + newline + rendered[position:]
    return runtime.SNAPSHOT_BEGIN + rendered + runtime.SNAPSHOT_END


def snapshot_envelope(rows: object, **kwargs: object) -> str:
    return snapshot_envelope_from_json(
        json.dumps(rows, ensure_ascii=False, separators=(",", ":")),
        **kwargs,  # type: ignore[arg-type]
    )


def snapshot_protocol_rows_from_json(
    payload: str,
    *,
    chunk_characters: int = runtime.SNAPSHOT_HEX_CHUNK_CHARACTERS,
) -> tuple[str, ...]:
    """Model sqlcmd rows from the fixed byte-aligned HEX chunk protocol."""

    if chunk_characters <= 0 or chunk_characters % 2:
        raise ValueError("Snapshot HEX chunks must have a positive even width")
    rendered = payload.encode("utf-16-le").hex().upper()
    chunks = tuple(
        rendered[offset : offset + chunk_characters]
        for offset in range(0, len(rendered), chunk_characters)
    )
    return (runtime.SNAPSHOT_BEGIN, *chunks, runtime.SNAPSHOT_END)


def snapshot_chunked_envelope(rows: object) -> str:
    payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
    return "\n".join(snapshot_protocol_rows_from_json(payload))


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
    if expected_output_type == runtime.SNAPSHOT_OUTPUT_TYPE:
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
        output = snapshot_envelope([row]).encode("utf-8")
        with tempfile.TemporaryDirectory() as temporary:
            runner = runtime.DurableCommandRunner(
                Path(temporary), launcher=FixedLauncher(FakeProcess(stdout=output))
            )
            outcome = runner.run(
                make_spec(("offline-fake", "snapshot"), expected_output_type=runtime.SNAPSHOT_OUTPUT_TYPE),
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

    def test_required_output_classes_reject_zero_stdout_but_optional_classes_allow_it(self) -> None:
        required = (
            runtime.SNAPSHOT_OUTPUT_TYPE,
            "SQLCMD_HELP",
            "SCALAR_RESULT",
            "AUTHENTICATION_SMOKE",
        )
        for expected_output_type in required:
            with self.subTest(expected_output_type=expected_output_type), tempfile.TemporaryDirectory() as temporary:
                runner = runtime.DurableCommandRunner(
                    Path(temporary),
                    launcher=FixedLauncher(FakeProcess(stdout=b"")),
                )
                with self.assertRaises(runtime.DurableCommandError) as caught:
                    runner.run(
                        make_spec(
                            ("offline-fake", "empty-required"),
                            expected_output_type=expected_output_type,
                        ),
                        process_environment={},
                    )
                result = strict_load(caught.exception.outcome.result_path)
                self.assertEqual(result["failure_classification"], "OUTPUT_CAPTURE_FAILED")
                self.assertEqual(result["expected_output_type"], expected_output_type)

        for expected_output_type in ("TEXT", "NONE", "SUBMITTED_SCRIPT"):
            with self.subTest(expected_output_type=expected_output_type), tempfile.TemporaryDirectory() as temporary:
                outcome = runtime.DurableCommandRunner(
                    Path(temporary),
                    launcher=FixedLauncher(FakeProcess(stdout=b"")),
                ).run(
                    make_spec(
                        ("offline-fake", "empty-allowed"),
                        expected_output_type=expected_output_type,
                    ),
                    process_environment={},
                )
                self.assertEqual(outcome.result["failure_classification"], "NONE")

    def test_scalar_and_authentication_policies_parse_and_fail_closed_on_stderr(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            scalar = runtime.DurableCommandRunner(
                Path(temporary),
                launcher=FixedLauncher(FakeProcess(stdout=b" 42\r\n")),
            ).run(
                make_spec(("offline-fake", "scalar"), expected_output_type="SCALAR_RESULT"),
                process_environment={},
            )
            self.assertEqual(scalar.parser_result.parsed_value, 42)

        with tempfile.TemporaryDirectory() as temporary:
            authenticated = runtime.DurableCommandRunner(
                Path(temporary),
                launcher=FixedLauncher(
                    FakeProcess(stdout=(runtime.AUTHENTICATION_SMOKE_EXPECTED + "\n").encode("utf-8"))
                ),
            ).run(
                make_spec(("offline-fake", "auth"), expected_output_type="AUTHENTICATION_SMOKE"),
                process_environment={},
            )
            self.assertEqual(authenticated.parser_result.status, "PASS")

        for expected_output_type, stdout, classification in (
            ("SCALAR_RESULT", b"1", "SCALAR_STDERR_UNEXPECTED"),
            (
                "AUTHENTICATION_SMOKE",
                runtime.AUTHENTICATION_SMOKE_EXPECTED.encode("utf-8"),
                "AUTHENTICATION_STDERR_UNEXPECTED",
            ),
        ):
            with self.subTest(expected_output_type=expected_output_type), tempfile.TemporaryDirectory() as temporary:
                runner = runtime.DurableCommandRunner(
                    Path(temporary),
                    launcher=FixedLauncher(FakeProcess(stdout=stdout, stderr=b"unexpected")),
                )
                with self.assertRaises(runtime.DurableCommandError) as caught:
                    runner.run(
                        make_spec(("offline-fake", "stderr"), expected_output_type=expected_output_type),
                        process_environment={},
                    )
                self.assertEqual(
                    caught.exception.outcome.result["failure_classification"],
                    classification,
                )

    def test_scalar_and_authentication_encoding_failures_identify_stream(self) -> None:
        authentication_stdout = runtime.AUTHENTICATION_SMOKE_EXPECTED.encode("utf-8")
        cases = (
            (
                "scalar-stdout",
                runtime.parse_scalar_output,
                b"\xff",
                b"",
                "SCALAR_STDOUT_ENCODING_INVALID",
            ),
            (
                "scalar-stderr",
                runtime.parse_scalar_output,
                b"1",
                b"\xff",
                "SCALAR_STDERR_ENCODING_INVALID",
            ),
            (
                "authentication-stdout",
                runtime.parse_authentication_smoke_output,
                b"\xff",
                b"",
                "AUTHENTICATION_STDOUT_ENCODING_INVALID",
            ),
            (
                "authentication-stderr",
                runtime.parse_authentication_smoke_output,
                authentication_stdout,
                b"\xff",
                "AUTHENTICATION_STDERR_ENCODING_INVALID",
            ),
        )
        for name, parser, stdout, stderr, classification in cases:
            with self.subTest(name=name), self.assertRaises(
                runtime.SnapshotParseError
            ) as caught:
                parser(stdout, stderr)
            self.assertEqual(caught.exception.classification, classification)

    def test_command_output_policies_are_explicit_and_submitted_stderr_is_retained(self) -> None:
        expected_policies = {
            runtime.SNAPSHOT_OUTPUT_TYPE: (
                "REQUIRED_NONEMPTY",
                "FAIL_CLOSED",
                "HEX_UTF16LE_JSON",
            ),
            "SUBMITTED_SCRIPT": (
                "OPTIONAL",
                "RETAIN_FOR_EXPECTED_SQL_ERROR_COMPARISON",
                "EXPECTED_SQL_ERROR_COMPARISON",
            ),
            "SCALAR_RESULT": ("REQUIRED_NONEMPTY", "FAIL_CLOSED", "SCALAR"),
            "AUTHENTICATION_SMOKE": (
                "REQUIRED_NONEMPTY",
                "FAIL_CLOSED",
                "AUTHENTICATION_SMOKE",
            ),
            "SQLCMD_HELP": (
                "REQUIRED_NONEMPTY",
                "DEDICATED_IDENTITY_EVIDENCE",
                "SQLCMD_IDENTITY",
            ),
        }
        for output_type, expected in expected_policies.items():
            with self.subTest(output_type=output_type):
                policy = runtime.output_policy_for(output_type)
                self.assertEqual(
                    (
                        policy.stdout_requirement,
                        policy.stderr_policy,
                        policy.parser_policy,
                    ),
                    expected,
                )

        retained_error = b"Msg 547, Level 16, State 0\r\nfixed synthetic failure\r\n"
        with tempfile.TemporaryDirectory() as temporary:
            outcome = runtime.DurableCommandRunner(
                Path(temporary),
                launcher=FixedLauncher(
                    FakeProcess(stdout=b"", stderr=retained_error, returncode=1)
                ),
            ).run(
                make_spec(
                    ("offline-fake", "submitted-error"),
                    expected_output_type="SUBMITTED_SCRIPT",
                ),
                process_environment={},
                raise_on_nonzero=False,
            )
            self.assertEqual(outcome.result["failure_classification"], "PROCESS_EXIT_NONZERO")
            self.assertEqual(outcome.result["parser_status"], "NOT_APPLICABLE")
            self.assertEqual(outcome.stderr_path.read_bytes(), retained_error)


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

    def test_wrapped_hex_utf16le_unicode_and_bom_parse(self) -> None:
        rows = [
            {"FeatureFlagId": 1, "FeatureKey": "α", "IsEnabled": True},
            {"FeatureFlagId": 2, "FeatureKey": "beta", "IsEnabled": False},
        ]
        payload = json.dumps(rows, ensure_ascii=False, indent=2)
        wrapped = "\ufeff\n" + snapshot_envelope_from_json(
            payload,
            lowercase=True,
            wrap_at=(1, 17, 63, 127),
        ) + "\n"
        parsed = runtime.parse_snapshot_output(wrapped, expected_table="dbo.FeatureFlags")
        self.assertEqual(parsed.status, "PASS")
        self.assertEqual(parsed.details["row_count"], 2)
        self.assertEqual(parsed.parsed_value, rows)
        self.assertEqual(parsed.details["canonical_sha256"], runtime.canonical_sha256(rows))

    def test_wrapped_multiline_json_and_bom_parse(self) -> None:
        """Preserve the original R4A regression under the revised transport."""

        self.test_wrapped_hex_utf16le_unicode_and_bom_parse()

    def test_bounded_multi_chunk_rows_round_trip_identical_decoded_bytes(self) -> None:
        rows = [
            {
                "SettingKey": "Multilingual",
                "SettingValue": "Line one\nLine two\r\nOmega-\u03a9-CJK-\u6f22\u5b57" * 4,
            }
        ]
        payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
        protocol_rows = snapshot_protocol_rows_from_json(payload)
        chunks = protocol_rows[1:-1]

        self.assertGreater(len(chunks), 1)
        self.assertTrue(
            all(
                0 < len(chunk) <= runtime.SNAPSHOT_HEX_CHUNK_CHARACTERS
                for chunk in chunks
            )
        )
        self.assertTrue(
            all(
                len(chunk) == runtime.SNAPSHOT_HEX_CHUNK_CHARACTERS
                for chunk in chunks[:-1]
            )
        )
        self.assertTrue(all(len(chunk) % 2 == 0 for chunk in chunks))
        self.assertEqual(
            bytes.fromhex("".join(chunks)),
            payload.encode("utf-16-le"),
        )

        parsed = runtime.parse_snapshot_output(
            "\r\n".join(protocol_rows),
            expected_table="dbo.ReleaseSettings",
        )
        self.assertEqual(parsed.parsed_value, rows)
        self.assertEqual(
            runtime.canonicalize_rows(parsed.parsed_value),
            runtime.canonicalize_rows(rows),
        )

    def test_every_protocol_allowed_even_hex_boundary_round_trips(self) -> None:
        rows = [{"value": "Omega-\u03a9-CJK-\u6f22\u5b57"}]
        payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
        rendered = payload.encode("utf-16-le").hex().upper()
        limit = runtime.SNAPSHOT_HEX_CHUNK_CHARACTERS

        for boundary in range(2, len(rendered), 2):
            with self.subTest(boundary=boundary):
                left = tuple(
                    rendered[offset : min(offset + limit, boundary)]
                    for offset in range(0, boundary, limit)
                )
                right = tuple(
                    rendered[offset : offset + limit]
                    for offset in range(boundary, len(rendered), limit)
                )
                chunks = (*left, *right)
                self.assertTrue(
                    all(
                        0 < len(chunk) <= limit and len(chunk) % 2 == 0
                        for chunk in chunks
                    )
                )
                self.assertEqual(
                    bytes.fromhex("".join(chunks)),
                    payload.encode("utf-16-le"),
                )
                parsed = runtime.parse_snapshot_output(
                    "\n".join(
                        (runtime.SNAPSHOT_BEGIN, *chunks, runtime.SNAPSHOT_END)
                    )
                )
                self.assertEqual(parsed.parsed_value, rows)

    def test_every_single_missing_payload_chunk_fails_closed(self) -> None:
        rows = [{"SettingKey": "LongValue", "SettingValue": "x" * 300}]
        payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
        protocol_rows = snapshot_protocol_rows_from_json(payload)
        chunks = protocol_rows[1:-1]
        self.assertGreater(len(chunks), 3)

        for missing_index in range(len(chunks)):
            with self.subTest(missing_index=missing_index):
                incomplete = (
                    runtime.SNAPSHOT_BEGIN,
                    *(
                        chunk
                        for index, chunk in enumerate(chunks)
                        if index != missing_index
                    ),
                    runtime.SNAPSHOT_END,
                )
                with self.assertRaises(runtime.SnapshotParseError):
                    runtime.parse_snapshot_output(
                        "\n".join(incomplete),
                        expected_table="dbo.ReleaseSettings",
                    )

    def test_missing_duplicate_reversed_and_blank_sentinels_fail_closed(self) -> None:
        self.assert_snapshot_failure("SNAPSHOT_OUTPUT_EMPTY", b" \r\n")
        self.assert_snapshot_failure("SNAPSHOT_SENTINEL_MISSING", "[]")
        self.assert_snapshot_failure(
            "SNAPSHOT_SENTINEL_MISSING",
            "5B005D00" + runtime.SNAPSHOT_END,
        )
        self.assert_snapshot_failure(
            "SNAPSHOT_SENTINEL_MISSING",
            runtime.SNAPSHOT_BEGIN + "5B005D00",
        )
        self.assert_snapshot_failure(
            "SNAPSHOT_SENTINEL_AMBIGUOUS",
            runtime.SNAPSHOT_BEGIN + runtime.SNAPSHOT_BEGIN + "5B005D00" + runtime.SNAPSHOT_END,
        )
        self.assert_snapshot_failure(
            "SNAPSHOT_SENTINEL_AMBIGUOUS",
            runtime.SNAPSHOT_BEGIN + "5B005D00" + runtime.SNAPSHOT_END + runtime.SNAPSHOT_END,
        )
        self.assert_snapshot_failure(
            "SNAPSHOT_SENTINEL_ORDER_INVALID",
            runtime.SNAPSHOT_END + "5B005D00" + runtime.SNAPSHOT_BEGIN,
        )
        self.assert_snapshot_failure(
            "SNAPSHOT_PAYLOAD_EMPTY",
            runtime.SNAPSHOT_BEGIN + " \r\n " + runtime.SNAPSHOT_END,
        )

    def test_invalid_duplicate_key_and_truncated_json_fail_closed(self) -> None:
        self.assert_snapshot_failure(
            "SNAPSHOT_JSON_INVALID",
            snapshot_envelope_from_json("not-json"),
        )
        self.assert_snapshot_failure(
            "SNAPSHOT_JSON_INVALID",
            snapshot_envelope_from_json('[{"a":1,"a":2}]'),
        )
        self.assert_snapshot_failure(
            "SNAPSHOT_JSON_TRUNCATED",
            snapshot_envelope_from_json('[{"a":1}'),
        )

    def test_unexpected_surrounding_output_and_stderr_fail_closed(self) -> None:
        wrapped = snapshot_envelope([])
        self.assert_snapshot_failure("SNAPSHOT_UNEXPECTED_SURROUNDING_OUTPUT", "heading\n" + wrapped)
        self.assert_snapshot_failure("SNAPSHOT_UNEXPECTED_SURROUNDING_OUTPUT", wrapped + "\n(1 row affected)")
        self.assert_snapshot_failure("SNAPSHOT_STDERR_UNEXPECTED", wrapped, "warning")

    def test_shape_columns_encoding_and_source_type_fail_closed(self) -> None:
        self.assert_snapshot_failure(
            "SNAPSHOT_SHAPE_INVALID",
            snapshot_envelope_from_json("{}"),
        )
        self.assert_snapshot_failure(
            "SNAPSHOT_SHAPE_INVALID",
            snapshot_envelope_from_json("[1]"),
        )
        self.assert_snapshot_failure(
            "SNAPSHOT_COLUMNS_INVALID",
            snapshot_envelope_from_json('[{"FeatureFlagId":1}]'),
            expected_table="dbo.FeatureFlags",
        )
        self.assert_snapshot_failure("SNAPSHOT_STDOUT_ENCODING_INVALID", b"\xff")
        self.assert_snapshot_failure(
            "SNAPSHOT_STDERR_ENCODING_INVALID",
            snapshot_envelope([]),
            b"\xff",
        )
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
                    snapshot_envelope(rows),
                    expected_table="dbo.FeatureFlags",
                )

    def test_modeled_sql_json_hex_chunks_preserve_lf_crlf_and_canonical_hashes(self) -> None:
        for value in ("Line one\nLine two", "Line one\r\nLine two"):
            rows = [{"SettingKey": "Multiline", "SettingValue": value}]
            parsed = runtime.parse_snapshot_output(
                snapshot_chunked_envelope(rows),
                expected_table="dbo.ReleaseSettings",
            )
            self.assertEqual(parsed.parsed_value[0]["SettingValue"], value)
            self.assertEqual(parsed.details["canonical_sha256"], runtime.canonical_sha256(rows))
            collapsed = [{"SettingKey": "Multiline", "SettingValue": value.replace("\r", "").replace("\n", "")}]
            self.assertNotEqual(
                parsed.details["canonical_sha256"],
                runtime.canonical_sha256(collapsed),
            )

    def test_chunked_unicode_and_empty_array_survive(self) -> None:
        rows = [{"SettingKey": "A_B", "SettingValue": "Ω漢字"}]
        parsed = runtime.parse_snapshot_output(
            snapshot_chunked_envelope(rows),
            expected_table="dbo.ReleaseSettings",
        )
        self.assertEqual(parsed.parsed_value, rows)
        empty = runtime.parse_snapshot_output(
            snapshot_chunked_envelope([]),
            expected_table="dbo.FeatureFlags",
        )
        self.assertEqual(empty.parsed_value, [])

    def test_invalid_odd_corrupt_and_truncated_hex_payloads_fail_closed(self) -> None:
        self.assert_snapshot_failure(
            "SNAPSHOT_HEX_INVALID",
            runtime.SNAPSHOT_BEGIN + "5B00Z00" + runtime.SNAPSHOT_END,
        )
        self.assert_snapshot_failure(
            "SNAPSHOT_HEX_ODD_LENGTH",
            runtime.SNAPSHOT_BEGIN + "ABC" + runtime.SNAPSHOT_END,
        )
        lone_high_surrogate = bytes((0x00, 0xD8)).hex().upper()
        self.assert_snapshot_failure(
            "SNAPSHOT_UTF16LE_INVALID",
            runtime.SNAPSHOT_BEGIN + lone_high_surrogate + runtime.SNAPSHOT_END,
        )
        odd_utf16_byte_count = bytes((0x5B, 0x00, 0x5D)).hex().upper()
        self.assert_snapshot_failure(
            "SNAPSHOT_UTF16LE_INVALID",
            runtime.SNAPSHOT_BEGIN + odd_utf16_byte_count + runtime.SNAPSHOT_END,
        )
        self.assert_snapshot_failure(
            "SNAPSHOT_JSON_TRUNCATED",
            snapshot_envelope_from_json('[{"SettingKey":"truncated"'),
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

    def test_empty_and_short_generic_secrets_are_rejected_before_redaction(self) -> None:
        for value in ("", "x", "seven77"):
            with self.subTest(length=len(value)), self.assertRaises(runtime.RuntimeHarnessError):
                runtime.SecretRedactor((value,))

        launcher = FixedLauncher(FakeProcess())
        with tempfile.TemporaryDirectory() as temporary:
            runner = runtime.DurableCommandRunner(Path(temporary), launcher=launcher)
            with self.assertRaises(runtime.RuntimeHarnessError):
                runner.run(
                    make_spec(
                        ("offline-fake", "short-secret-env"),
                        environment_names=("TEST_SECRET",),
                    ),
                    process_environment={"TEST_SECRET": "x"},
                )
        self.assertEqual(launcher.calls, [])

        parent = {
            "PATH": "synthetic-path",
            "SYSTEMROOT": "synthetic-system-root",
            "USERPROFILE": "synthetic-user-profile",
        }
        with self.assertRaises(runtime.RuntimeHarnessError):
            runtime.build_future_docker_child_environment(
                parent,
                sa_password="x" * (runtime.LIVE_SQL_CREDENTIAL_MINIMUM_LENGTH - 1),
            )

    def test_generated_live_sql_credential_shape_is_redacted_without_registration(self) -> None:
        credential = "Pg!9aA" + ("A" * 32)
        redactor = runtime.SecretRedactor()
        message = f"adapter failure included {credential} in diagnostic"
        self.assertTrue(redactor.contains_prohibited_credential_text(message))
        sanitized = redactor.redact_text(message)
        self.assertNotIn(credential, sanitized)
        self.assertIn(runtime.REDACTED_CREDENTIAL, sanitized)

    def test_overlapping_secret_values_redact_longest_first_across_chunks(self) -> None:
        shorter = "abcdefgh"
        longer = "abcdefgh-overlap-value"
        redactor = runtime.SecretRedactor((shorter, longer))
        for split in range(1, len(longer.encode("utf-8"))):
            stream = redactor.stream()
            payload = ("before:" + longer + ":after").encode("utf-8")
            retained = stream.feed(payload[:split])
            retained += stream.feed(payload[split:])
            retained += stream.finish()
            self.assertEqual(
                retained,
                b"before:" + runtime.REDACTED_CREDENTIAL.encode("utf-8") + b":after",
            )

        end_of_stream = redactor.stream()
        retained_shorter = end_of_stream.feed(shorter.encode("utf-8"))
        retained_shorter += end_of_stream.finish()
        self.assertEqual(
            retained_shorter,
            runtime.REDACTED_CREDENTIAL.encode("utf-8"),
        )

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

    def test_complete_result_loader_rejects_same_size_stream_hash_tampering(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            outcome = runtime.DurableCommandRunner(
                Path(temporary),
                launcher=FixedLauncher(
                    FakeProcess(stdout=b"stdout", stderr=b"stderr")
                ),
            ).run(make_spec(("offline-fake", "hash-binding")), process_environment={})
            for stream_path in (outcome.stdout_path, outcome.stderr_path):
                with self.subTest(stream=stream_path.name):
                    original = stream_path.read_bytes()
                    self.assertEqual(len(original), len(b"tamper"))
                    stream_path.write_bytes(b"tamper")
                    with self.assertRaises(runtime.EvidencePersistenceError):
                        runtime.AtomicJsonStore.load_complete(outcome.result_path)
                    stream_path.write_bytes(original)
                    runtime.AtomicJsonStore.load_complete(outcome.result_path)

    def test_complete_result_loader_binds_command_output_class(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            outcome = runtime.DurableCommandRunner(
                Path(temporary),
                launcher=FixedLauncher(FakeProcess(stdout=b"retained")),
            ).run(
                make_spec(("offline-fake", "output-class"), expected_output_type="TEXT"),
                process_environment={},
            )
            forged = strict_load(outcome.result_path)
            forged["expected_output_type"] = "SQLCMD_HELP"
            runtime.AtomicJsonStore().atomic_write_json(outcome.result_path, forged)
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

    def test_string_key_order_is_preserved_without_python_collation_emulation(self) -> None:
        sql_server_order = [
            {"SettingKey": "AB", "SettingValue": "first"},
            {"SettingKey": "A_B", "SettingValue": "punctuation"},
            {"SettingKey": "abc", "SettingValue": "lower"},
            {"SettingKey": "ABC", "SettingValue": "upper"},
        ]
        reverse_order = list(reversed(sql_server_order))
        for rows in (sql_server_order, reverse_order):
            parsed = runtime.parse_snapshot_output(
                snapshot_envelope(rows),
                expected_table="dbo.ReleaseSettings",
            )
            self.assertEqual(parsed.parsed_value, rows)
            self.assertEqual(parsed.details["canonical_sha256"], runtime.canonical_sha256(rows))
        self.assertNotEqual(
            runtime.canonical_sha256(sql_server_order),
            runtime.canonical_sha256(reverse_order),
        )

        duplicate = [
            {"SettingKey": "same", "SettingValue": "one"},
            {"SettingKey": "different", "SettingValue": "two"},
            {"SettingKey": "same", "SettingValue": "three"},
        ]
        with self.assertRaises(runtime.SnapshotParseError) as caught:
            runtime.parse_snapshot_output(
                snapshot_envelope(duplicate),
                expected_table="dbo.ReleaseSettings",
            )
        self.assertEqual(caught.exception.classification, "SNAPSHOT_KEY_DUPLICATE")

    def test_table_catalog_is_exact(self) -> None:
        observed = {
            name: (definition.columns, definition.key_columns)
            for name, definition in runtime.TABLE_CATALOG.items()
        }
        self.assertEqual(observed, EXPECTED_TABLE_CATALOG)

    def test_fixed_snapshot_queries_are_explicit_and_deterministic(self) -> None:
        chunk_type = f"varchar({runtime.SNAPSHOT_HEX_CHUNK_CHARACTERS})"
        self.assertEqual(runtime.SNAPSHOT_HEX_CHUNK_CHARACTERS % 2, 0)
        self.assertEqual((runtime.SNAPSHOT_HEX_CHUNK_CHARACTERS // 2) % 2, 1)
        self.assertLess(runtime.SNAPSHOT_HEX_CHUNK_CHARACTERS, 80)
        for table_name, definition in runtime.TABLE_CATALOG.items():
            first = runtime.generate_snapshot_query(table_name)
            second = runtime.generate_snapshot_query(table_name)
            self.assertEqual(first, second)
            self.assertNotIn("SELECT *", first.upper())
            self.assertEqual(first.count(runtime.SNAPSHOT_BEGIN), 1)
            self.assertEqual(first.count(runtime.SNAPSHOT_END), 1)
            self.assertIn("DECLARE @snapshot nvarchar(max)", first)
            self.assertIn("DECLARE @payload varbinary(max)", first)
            self.assertIn("CONVERT(varbinary(max), COALESCE(@snapshot, N'[]'))", first)
            self.assertIn("DECLARE @payload_hex varchar(max)", first)
            self.assertIn("CONVERT(varchar(max), @payload, 2)", first)
            self.assertIn(f"[ProtocolRow] {chunk_type} NOT NULL", first)
            self.assertIn(
                f"CONVERT({chunk_type}, SUBSTRING(@payload_hex, @hex_offset + 1, "
                f"{runtime.SNAPSHOT_HEX_CHUNK_CHARACTERS}))",
                first,
            )
            self.assertIn(
                f"SET @hex_offset += {runtime.SNAPSHOT_HEX_CHUNK_CHARACTERS};",
                first,
            )
            self.assertIn(
                "WHILE @hex_offset < DATALENGTH(@payload_hex)",
                first,
            )
            self.assertEqual(
                first.count(
                    "INSERT INTO @snapshot_rows ([ChunkOrdinal], [ProtocolRow])"
                ),
                3,
            )
            self.assertIn(
                "SELECT [ProtocolRow]\nFROM @snapshot_rows\nORDER BY [ChunkOrdinal];",
                first,
            )
            displayed_select = first[first.rindex("SELECT [ProtocolRow]") :]
            self.assertNotIn("(max)", displayed_select.lower())
            self.assertNotIn("SELECT @payload_hex", first)
            self.assertNotIn("+ CONVERT(varchar(max), @payload, 2)", first)
            self.assertIn(
                f"VALUES (@chunk_ordinal, '{runtime.SNAPSHOT_BEGIN}');",
                first,
            )
            self.assertIn(
                f"VALUES (@chunk_ordinal, '{runtime.SNAPSHOT_END}');",
                first,
            )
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
        ):
            with self.subTest(change=change), self.assertRaises(runtime.RuntimeHarnessError):
                runtime.build_snapshot_state_record(**{**base, **change})

        live = runtime.build_snapshot_state_record(
            **base,
            evidence_mode="LIVE_DISPOSABLE_SQLSERVER",
            sql_server_version="SQL Server 2022 synthetic retained version",
        )
        self.assertTrue(live["live_sql_server_observation"])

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
        live_record = runtime.build_sqlcmd_identity_record(
            probe_output=help_output,
            probe_command_id=self.COMMAND_ID,
            probe_output_path=f"commands/{self.COMMAND_ID}/stdout.txt",
            evidence_mode="LIVE_DISPOSABLE_SQLSERVER",
        )
        runtime.require_sqlcmd_identity_ready(live_record)
        self.assertTrue(live_record["live_probe_observation"])
        self.assertEqual(live_record["probe_status"], "OBSERVED")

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
        )
        self.assertEqual(runtime.FutureCommandFactory.SQLCMD_SNAPSHOT_OPTIONS, expected_options)
        self.assertEqual(runtime.FutureCommandFactory.sqlcmd_options(), expected_options)
        master_options = runtime.FutureCommandFactory.sqlcmd_options("master")
        expected_master = list(expected_options)
        expected_master[expected_master.index("-d") + 1] = "master"
        self.assertEqual(master_options, tuple(expected_master))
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
        for options in (expected_options, master_options, argv):
            with self.subTest(options=options):
                adjacent = tuple(zip(options, options[1:]))
                self.assertIn(("-h", "-1"), adjacent)
                self.assertNotIn("-y", options)
                self.assertFalse("-h" in options and ("-y", "0") in adjacent)
        with self.assertRaises(runtime.RuntimeHarnessError):
            runtime.FutureCommandFactory.sqlcmd_snapshot_argv("dbo.NotApproved")

    def test_readiness_poll_is_one_fixed_quiet_predicate_without_internal_loop(self) -> None:
        argv = runtime.FutureCommandFactory.readiness_argv()
        self.assertEqual(
            (
                "docker",
                "--context",
                runtime.FUTURE_DOCKER_CONTEXT,
                "exec",
                runtime.FUTURE_CONTAINER_NAME,
                "bash",
                "-c",
            ),
            argv[:-1],
        )
        self.assertEqual(
            "test -f /var/opt/mssql/log/errorlog && "
            "grep -Fq 'SQL Server is now ready for client connections' "
            "/var/opt/mssql/log/errorlog",
            argv[-1],
        )
        self.assertNotIn("while", argv[-1])
        self.assertNotIn("sleep", argv[-1])
        self.assertEqual(60, runtime.FutureCommandFactory.READINESS_MAX_ATTEMPTS)
        self.assertEqual(2.0, runtime.FutureCommandFactory.READINESS_INTERVAL_SECONDS)

    def test_runtime_evidence_gitattributes_policy_is_narrow_and_root_anchored(self) -> None:
        repository_root = VALIDATION_ROOT.parents[2]
        attributes = (repository_root / ".gitattributes").read_text(
            encoding="utf-8"
        ).splitlines()
        self.assertEqual(
            ["/artifacts/results/r4d-runtime-validation/** -text"],
            attributes,
        )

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
        self.assertIn("RUNTIME_HARNESS_MODE: R4C_OFFLINE_ONLY", rendered)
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
            "schema_version": "1.1",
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
            "schema_version": "1.1",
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
            "stdout_sha256": runtime.sha256_bytes(b""),
            "stderr_sha256": runtime.sha256_bytes(b""),
            "expected_output_type": "TEXT",
            "parser_status": "NOT_APPLICABLE",
            "parser_result": None,
            "failure_classification": "NONE",
            "launch_exception": None,
            "credential_redaction_applied": True,
            "sensitive_values_retained": False,
        }

    def readiness_attempt_record(self) -> dict[str, object]:
        command_id = self.command_id()
        return {
            "schema_version": "1.1",
            "artifact_type": "READINESS_ATTEMPT",
            "record_type": "READINESS_ATTEMPT",
            "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
            "record_state": "FINAL",
            "evidence_complete": True,
            "attempt_number": 1,
            "command_record": f"commands/{command_id}/command.json",
            "result_record": f"commands/{command_id}/result.json",
            "started_at": self.timestamp(),
            "finished_at": self.timestamp(),
            "exit_code": 0,
            "stdout_byte_count": 0,
            "stderr_byte_count": 0,
            "process_failure_classification": "NONE",
            "interpretation": "READY",
            "credential_redaction_applied": True,
            "sensitive_values_retained": False,
        }

    def readiness_result_record(self) -> dict[str, object]:
        attempt_path = "run/readiness/attempt-001.json"
        return {
            "schema_version": "1.1",
            "artifact_type": "READINESS_RESULT",
            "record_type": "READINESS_RESULT",
            "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
            "record_state": "FINAL",
            "evidence_complete": True,
            "status": "READY",
            "failure_classification": "NONE",
            "attempt_count": 1,
            "attempt_record_paths": [attempt_path],
            "ready_attempt_record": attempt_path,
            "blocking_attempt_record": None,
            "created_at_utc": self.timestamp(),
            "credential_redaction_applied": True,
            "sensitive_values_retained": False,
        }

    def snapshot_record(self) -> dict[str, object]:
        rows: list[dict[str, object]] = []
        command_id = self.command_id()
        return {
            "schema_version": "1.1",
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
                "array_order": "SQL_SERVER_ORDER_BY_PRESERVED",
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
            "schema_version": "1.1",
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

    def case_runtime_record(
        self,
        *,
        classification: str = "BLOCKED_BY_INFRASTRUCTURE",
    ) -> dict[str, object]:
        case = runtime.FixedCorpusCatalog.load_fixed()[0]
        truth = runtime.read_strict_json(case.ground_truth_path)
        expected = [
            item["kind"]
            for item in truth["execution"]["expected_runtime_observations"]
        ]
        blocked = classification == "BLOCKED_BY_INFRASTRUCTURE"
        refs = {
            "sqlcmd_identity_record": None if blocked else "identity/sqlcmd.json",
            "authentication_record": None if blocked else "run/authentication.json",
            "sql_server_identity_record": None if blocked else "run/sql_server_identity.json",
            "submitted_script_binding_records": []
            if blocked
            else [
                "cases/case_01/submitted_binding_preexecution.json",
                "cases/case_01/submitted_binding_first_run.json",
                "cases/case_01/submitted_binding_second_run.json",
            ],
            "precondition_record_paths": [] if blocked else ["cases/case_01/pre_01.json"],
            "pre_state_record_paths": [] if blocked else ["cases/case_01/pre_state.json"],
            "first_run_command_record": None if blocked else "commands/cmd-000001-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/command.json",
            "first_run_sql_error_record": None,
            "first_post_state_record_paths": [] if blocked else ["cases/case_01/first_post_state.json"],
            "first_postcondition_record_paths": [] if blocked else ["cases/case_01/post_01_first.json"],
            "first_state_diff_record": None if blocked else "cases/case_01/first_diff.json",
            "second_run_command_record": None if blocked else "commands/cmd-000002-bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb/command.json",
            "second_run_sql_error_record": None,
            "second_post_state_record_paths": [] if blocked else ["cases/case_01/second_post_state.json"],
            "second_postcondition_record_paths": [] if blocked else ["cases/case_01/post_01_second.json"],
            "second_state_diff_record": None if blocked else "cases/case_01/second_diff.json",
            "blocking_command_record": "cases/case_01/blocking_command.json" if blocked else None,
            "blocking_evidence_record": "cases/case_01/blocking_evidence.json" if blocked else None,
        }
        supporting: list[str] = []
        for value in refs.values():
            if isinstance(value, str):
                supporting.append(value)
            elif isinstance(value, list):
                supporting.extend(value)
        return {
            "schema_version": "1.1",
            "artifact_type": "CASE_RUNTIME_VALIDATION",
            "record_type": "CASE_RUNTIME_VALIDATION",
            "evidence_mode": "OFFLINE_TEST" if blocked else "LIVE_DISPOSABLE_SQLSERVER",
            "live_sql_server_observation": not blocked,
            "record_state": "FINAL",
            "evidence_complete": not blocked,
            "case_id": case.case_id,
            "corpus_commit": runtime.FIXED_CORPUS_COMMIT,
            "corpus_digest": runtime.FIXED_CORPUS_NORMALIZED_SHA256,
            "image_digest": runtime.FUTURE_SQL_SERVER_IMAGE_DIGEST,
            "sql_server_version": None if blocked else "16.0.1000.6",
            "database_collation": None if blocked else "SQL_Latin1_General_CP1_CI_AS",
            "authentication_identity_category": "SA_DISPOSABLE_SYNTHETIC_CONTAINER_ONLY",
            "script_sha256": runtime.sha256_bytes(case.script_path.read_bytes()),
            "seed_sha256": runtime.sha256_bytes(case.seed_path.read_bytes()),
            "contract_sha256": runtime.sha256_bytes(case.contract_path.read_bytes()),
            "ground_truth_sha256": runtime.sha256_bytes(case.ground_truth_path.read_bytes()),
            **refs,
            "idempotency_result": "NOT_EVALUATED" if blocked else "MATCHED",
            "expected_runtime_observations": expected,
            "observed_runtime_observations": [] if blocked else expected,
            "runtime_classification": classification,
            "supporting_artifact_paths": supporting,
            "created_at_utc": self.timestamp(),
        }

    @staticmethod
    def _write_case_support_record(
        evidence_root: Path,
        relative_path: str,
        record: dict[str, object],
    ) -> None:
        runtime.AtomicJsonStore().atomic_write_json(
            evidence_root / Path(relative_path),
            record,
        )

    @staticmethod
    def _refresh_case_supporting_paths(record: dict[str, object]) -> None:
        supporting: list[str] = []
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
            value = record[field_name]
            if isinstance(value, str):
                supporting.append(value)
        for field_name in (
            "precondition_record_paths",
            "pre_state_record_paths",
            "first_post_state_record_paths",
            "first_postcondition_record_paths",
            "second_post_state_record_paths",
            "second_postcondition_record_paths",
            "submitted_script_binding_records",
        ):
            supporting.extend(str(value) for value in record[field_name])
        record["supporting_artifact_paths"] = supporting

    def _write_submitted_script_command_pair(
        self,
        evidence_root: Path,
        relative_command_path: str,
        *,
        operation: str,
    ) -> None:
        case = runtime.FixedCorpusCatalog.load_fixed()[0]
        command_path = Path(relative_command_path)
        command_id = command_path.parent.name
        script_path = case.script_path.relative_to(runtime.REPO_ROOT).as_posix()
        command = self.command_record()
        command.update(
            {
                "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
                "live_execution_authorized": True,
                "command_id": command_id,
                "logical_operation": operation,
                "query_identity": {
                    "applicability": "APPLICABLE",
                    "purpose": "SUBMITTED_SCRIPT_CASE_01",
                    "source_kind": "COMMITTED_FILE",
                    "query_text": None,
                    "query_file_path": script_path,
                    "query_sha256": runtime.sha256_bytes(case.script_path.read_bytes()),
                },
                "sanitized_argv": list(
                    runtime.FutureCommandFactory.sqlcmd_submitted_script_argv(
                        case.case_id
                    )
                ),
                "executable": {
                    "identity": "DOCKER",
                    "path": "docker",
                    "variant": "DOCKER_CLI",
                },
                "environment_variable_names": ["MSSQL_SA_PASSWORD"],
                "working_directory": "<REPOSITORY_ROOT>",
                "expected_output_type": "SUBMITTED_SCRIPT",
            }
        )
        result = self.result_record()
        result.update(
            {
                "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
                "live_execution_observed": True,
                "command_id": command_id,
                "stdout_path": f"commands/{command_id}/stdout.txt",
                "stderr_path": f"commands/{command_id}/stderr.txt",
                "expected_output_type": "SUBMITTED_SCRIPT",
            }
        )
        directory = evidence_root / command_path.parent
        store = runtime.AtomicJsonStore()
        store.atomic_write_json(directory / "command.json", command)
        store.atomic_write_bytes(directory / "stdout.txt", b"")
        store.atomic_write_bytes(directory / "stderr.txt", b"")
        store.atomic_write_json(directory / "result.json", result)

    def _write_snapshot_command_pair(
        self,
        evidence_root: Path,
        snapshot: dict[str, object],
    ) -> None:
        command_id = str(snapshot["command_id"])
        table_name = str(snapshot["table_name"])
        query_text = runtime.generate_snapshot_query(table_name)
        query_sha256 = runtime.sha256_bytes(query_text.encode("utf-8"))
        stdout = snapshot_envelope(snapshot["rows"]).encode("utf-8")
        parsed = runtime.parse_snapshot_output(stdout, expected_table=table_name)

        command = self.command_record()
        command.update(
            {
                "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
                "live_execution_authorized": True,
                "command_id": command_id,
                "logical_operation": "snapshot-state",
                "case_id": snapshot["case_id"],
                "snapshot_table": table_name,
                "query_identity": {
                    "applicability": "APPLICABLE",
                    "purpose": f"SNAPSHOT_{table_name}",
                    "source_kind": "GENERATED_FILE",
                    "query_text": query_text,
                    "query_file_path": "query.sql",
                    "query_sha256": query_sha256,
                },
                "sanitized_argv": [
                    "docker",
                    "--context",
                    runtime.FUTURE_DOCKER_CONTEXT,
                    "exec",
                    runtime.FUTURE_CONTAINER_NAME,
                    runtime.FUTURE_SQLCMD_PATH,
                    "-i",
                    f"{runtime.FUTURE_CONTAINER_ROOT}/queries/fixture.sql",
                ],
                "executable": {
                    "identity": "DOCKER",
                    "path": "docker",
                    "variant": "DOCKER_CLI",
                },
                "environment_variable_names": ["MSSQL_SA_PASSWORD"],
                "working_directory": "<REPOSITORY_ROOT>",
                "expected_output_type": runtime.SNAPSHOT_OUTPUT_TYPE,
            }
        )
        result = self.result_record()
        result.update(
            {
                "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
                "live_execution_observed": True,
                "command_id": command_id,
                "stdout_path": f"commands/{command_id}/stdout.txt",
                "stderr_path": f"commands/{command_id}/stderr.txt",
                "stdout_byte_count": len(stdout),
                "stdout_sha256": runtime.sha256_bytes(stdout),
                "stderr_sha256": runtime.sha256_bytes(b""),
                "expected_output_type": runtime.SNAPSHOT_OUTPUT_TYPE,
                "parser_status": "SUCCESS",
                "parser_result": parsed.record(),
            }
        )
        directory = evidence_root / "commands" / command_id
        store = runtime.AtomicJsonStore()
        store.atomic_write_json(directory / "command.json", command)
        store.atomic_write_bytes(directory / "query.sql", query_text.encode("utf-8"))
        store.atomic_write_bytes(directory / "stdout.txt", stdout)
        store.atomic_write_bytes(directory / "stderr.txt", b"")
        store.atomic_write_json(directory / "result.json", result)

    def _materialize_matched_case_bundle(
        self,
        evidence_root: Path,
    ) -> dict[str, object]:
        """Create a live-shaped, temporary metadata fixture without execution."""

        record = self.case_runtime_record(classification="MATCHED")
        case = runtime.FixedCorpusCatalog.load_fixed()[0]
        contract = runtime.read_strict_json(case.contract_path)

        def write_live_pair(
            command_id: str,
            *,
            logical_operation: str,
            expected_output_type: str,
            stdout: bytes = b"",
            stderr: bytes = b"",
            case_id: str | None = case.case_id,
            argv: list[str] | None = None,
            query_identity: dict[str, object] | None = None,
            parser: runtime.ParserResult | None = None,
            exit_code: int = 0,
            environment_names: list[str] | None = None,
            timeout_ms: int = 1000,
        ) -> tuple[str, str]:
            command = self.command_record()
            command.update(
                {
                    "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
                    "live_execution_authorized": True,
                    "command_id": command_id,
                    "logical_operation": logical_operation,
                    "case_id": case_id,
                    "query_identity": query_identity
                    or {
                        "applicability": "NOT_APPLICABLE",
                        "purpose": logical_operation.upper().replace("-", "_"),
                        "source_kind": "NONE",
                        "query_text": None,
                        "query_file_path": None,
                        "query_sha256": None,
                    },
                    "sanitized_argv": argv
                    or ["docker", "--context", runtime.FUTURE_DOCKER_CONTEXT, "version"],
                    "executable": {
                        "identity": "DOCKER",
                        "path": "docker",
                        "variant": "DOCKER_CLI",
                    },
                    "environment_variable_names": environment_names
                    if environment_names is not None
                    else ["MSSQL_SA_PASSWORD"],
                    "working_directory": "<REPOSITORY_ROOT>",
                    "expected_output_type": expected_output_type,
                    "timeout_ms": timeout_ms,
                }
            )
            result = self.result_record()
            result.update(
                {
                    "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
                    "live_execution_observed": True,
                    "command_id": command_id,
                    "exit_code": exit_code,
                    "stdout_path": f"commands/{command_id}/stdout.txt",
                    "stderr_path": f"commands/{command_id}/stderr.txt",
                    "stdout_byte_count": len(stdout),
                    "stderr_byte_count": len(stderr),
                    "stdout_sha256": runtime.sha256_bytes(stdout),
                    "stderr_sha256": runtime.sha256_bytes(stderr),
                    "expected_output_type": expected_output_type,
                    "parser_status": "SUCCESS" if parser is not None else "NOT_APPLICABLE",
                    "parser_result": parser.record() if parser is not None else None,
                    "failure_classification": "NONE" if exit_code == 0 else "PROCESS_EXIT_NONZERO",
                }
            )
            directory = evidence_root / "commands" / command_id
            store = runtime.AtomicJsonStore()
            store.atomic_write_json(directory / "command.json", command)
            store.atomic_write_bytes(directory / "stdout.txt", stdout)
            store.atomic_write_bytes(directory / "stderr.txt", stderr)
            store.atomic_write_json(directory / "result.json", result)
            return (
                f"commands/{command_id}/command.json",
                f"commands/{command_id}/result.json",
            )

        identity_output = (
            b"Microsoft (R) SQL Server Command Line Tool\n"
            b"Version 18.0\n"
            b"-S -U -d -C -b -r[0|1] -l -t -h -w -y -i\n"
        )
        identity_command_id = "cmd-000000-" + ("0" * 32)
        write_live_pair(
            identity_command_id,
            logical_operation="sqlcmd-identity",
            expected_output_type="SQLCMD_HELP",
            stdout=identity_output,
            case_id=None,
            argv=list(runtime.FutureCommandFactory.sqlcmd_help_argv()),
            environment_names=sorted(runtime.FUTURE_DOCKER_HOST_ENV_ALLOWLIST),
            timeout_ms=runtime.FutureCommandFactory.CONTROL_TIMEOUT_SECONDS * 1000,
        )
        identity = runtime.build_sqlcmd_identity_record(
            probe_output=identity_output,
            probe_command_id=identity_command_id,
            probe_output_path=f"commands/{identity_command_id}/stdout.txt",
            evidence_mode="LIVE_DISPOSABLE_SQLSERVER",
            captured_at=self.timestamp(),
        )
        self._write_case_support_record(
            evidence_root,
            str(record["sqlcmd_identity_record"]),
            identity,
        )

        auth_id = "cmd-000010-" + ("1" * 32)
        auth_stdout = (runtime.AUTHENTICATION_SMOKE_EXPECTED + "\n").encode()
        auth_parser = runtime.parse_authentication_smoke_output(auth_stdout)
        auth_command, auth_result = write_live_pair(
            auth_id,
            logical_operation="authentication-smoke",
            expected_output_type="AUTHENTICATION_SMOKE",
            stdout=auth_stdout,
            case_id=None,
            parser=auth_parser,
        )
        self._write_case_support_record(
            evidence_root,
            str(record["authentication_record"]),
            {
                "schema_version": "1.1",
                "artifact_type": "AUTHENTICATION_RESULT",
                "record_type": "AUTHENTICATION_RESULT",
                "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
                "live_sql_server_observation": True,
                "record_state": "FINAL",
                "evidence_complete": True,
                "authentication_identity_category": "SA_DISPOSABLE_SYNTHETIC_CONTAINER_ONLY",
                "password_argument_used": False,
                "command_record": auth_command,
                "result_record": auth_result,
                "created_at_utc": self.timestamp(),
            },
        )

        server_id = "cmd-000011-" + ("2" * 32)
        server_stdout = (
            runtime.SERVER_IDENTITY_BEGIN
            + str(record["sql_server_version"])
            + "|"
            + str(record["database_collation"])
            + runtime.SERVER_IDENTITY_END
            + "\n"
        ).encode()
        server_command, server_result = write_live_pair(
            server_id,
            logical_operation="server-identity",
            expected_output_type="TEXT",
            stdout=server_stdout,
            case_id=None,
        )
        self._write_case_support_record(
            evidence_root,
            str(record["sql_server_identity_record"]),
            {
                "schema_version": "1.1",
                "artifact_type": "SQL_SERVER_IDENTITY",
                "record_type": "SQL_SERVER_IDENTITY",
                "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
                "live_sql_server_observation": True,
                "record_state": "FINAL",
                "evidence_complete": True,
                "sql_server_version": record["sql_server_version"],
                "database_collation": record["database_collation"],
                "stdout_sha256": runtime.sha256_bytes(server_stdout),
                "command_record": server_command,
                "result_record": server_result,
                "created_at_utc": self.timestamp(),
            },
        )

        binding_checkpoints = ("PREEXECUTION", "FIRST_RUN", "SECOND_RUN")
        for index, (relative, checkpoint) in enumerate(
            zip(record["submitted_script_binding_records"], binding_checkpoints, strict=True),
            start=20,
        ):
            binding_id = f"cmd-{index:06d}-" + (f"{index:x}"[-1] * 32)
            container_script = f"{runtime.FUTURE_CONTAINER_ROOT}/cases/{case.case_id}/submitted.sql"
            binding_stdout = f"{record['script_sha256']}  {container_script}\n".encode()
            query_identity = {
                "applicability": "APPLICABLE",
                "purpose": f"VERIFY_SUBMITTED_{checkpoint}",
                "source_kind": "COMMITTED_FILE",
                "query_text": None,
                "query_file_path": f"evals/draft/cases/{case.case_id}.sql",
                "query_sha256": record["script_sha256"],
            }
            binding_command, binding_result = write_live_pair(
                binding_id,
                logical_operation="verify-submitted-hash",
                expected_output_type="TEXT",
                stdout=binding_stdout,
                argv=[
                    *runtime.FutureCommandFactory.docker_prefix(),
                    "exec",
                    runtime.FUTURE_CONTAINER_NAME,
                    "sha256sum",
                    "--",
                    container_script,
                ],
                query_identity=query_identity,
            )
            self._write_case_support_record(
                evidence_root,
                str(relative),
                {
                    "schema_version": "1.1",
                    "artifact_type": "SUBMITTED_SCRIPT_BINDING",
                    "record_type": "SUBMITTED_SCRIPT_BINDING",
                    "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
                    "live_sql_server_observation": True,
                    "record_state": "FINAL",
                    "evidence_complete": True,
                    "case_id": case.case_id,
                    "checkpoint": checkpoint,
                    "committed_script_path": f"evals/draft/cases/{case.case_id}.sql",
                    "container_script_path": container_script,
                    "expected_script_sha256": record["script_sha256"],
                    "observed_container_sha256": record["script_sha256"],
                    "stdout_sha256": runtime.sha256_bytes(binding_stdout),
                    "comparison_status": "MATCHED",
                    "command_record": binding_command,
                    "result_record": binding_result,
                    "created_at_utc": self.timestamp(),
                },
            )

        precondition_paths: list[str] = []
        for index, condition in enumerate(contract.get("preconditions", []), start=1):
            relative = f"cases/{case.case_id}/precondition_{index:02d}.json"
            precondition_paths.append(relative)
            scalar = int(condition["assertion"]["expected"])
            scalar_stdout = f"{scalar}\n".encode()
            scalar_id = f"cmd-{100 + index:06d}-" + (f"{index:x}"[-1] * 32)
            scalar_command, scalar_result = write_live_pair(
                scalar_id,
                logical_operation="condition-query",
                expected_output_type="SCALAR_RESULT",
                stdout=scalar_stdout,
                parser=runtime.parse_scalar_output(scalar_stdout),
            )
            self._write_case_support_record(
                evidence_root,
                relative,
                {
                    "schema_version": "1.1",
                    "artifact_type": "CONDITION_RESULT",
                    "case_id": case.case_id,
                    "record_type": "CONDITION_RESULT",
                    "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
                    "live_sql_server_observation": True,
                    "record_state": "FINAL",
                    "evidence_complete": True,
                    "phase": "PRECONDITION",
                    "condition_id": condition["id"],
                    "query_sha256": runtime.sha256_bytes(condition["query"].encode()),
                    "operator": "equals",
                    "expected_value": scalar,
                    "observed_value": scalar,
                    "comparison_status": "MATCHED",
                    "command_record": scalar_command,
                    "result_record": scalar_result,
                    "created_at_utc": self.timestamp(),
                },
            )
        record["precondition_record_paths"] = precondition_paths

        postconditions = list(contract.get("postconditions", []))
        for field_name, suffix in (
            ("first_postcondition_record_paths", "first"),
            ("second_postcondition_record_paths", "second"),
        ):
            paths: list[str] = []
            for index, condition in enumerate(postconditions, start=1):
                relative = (
                    f"cases/{case.case_id}/postcondition_{index:02d}_{suffix}.json"
                )
                paths.append(relative)
                scalar = int(condition["assertion"]["expected"])
                scalar_stdout = f"{scalar}\n".encode()
                scalar_id = f"cmd-{200 + index + (50 if suffix == 'second' else 0):06d}-" + (
                    ("a" if suffix == "first" else "b") * 32
                )
                scalar_command, scalar_result = write_live_pair(
                    scalar_id,
                    logical_operation="condition-query",
                    expected_output_type="SCALAR_RESULT",
                    stdout=scalar_stdout,
                    parser=runtime.parse_scalar_output(scalar_stdout),
                )
                self._write_case_support_record(
                    evidence_root,
                    relative,
                    {
                        "schema_version": "1.1",
                        "artifact_type": "CONDITION_RESULT",
                        "case_id": case.case_id,
                        "record_type": "CONDITION_RESULT",
                        "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
                        "live_sql_server_observation": True,
                        "record_state": "FINAL",
                        "evidence_complete": True,
                        "phase": f"{suffix.upper()}_POSTCONDITION",
                        "condition_id": condition["id"],
                        "query_sha256": runtime.sha256_bytes(condition["query"].encode()),
                        "operator": "equals",
                        "expected_value": scalar,
                        "observed_value": scalar,
                        "comparison_status": "MATCHED",
                        "command_record": scalar_command,
                        "result_record": scalar_result,
                        "created_at_utc": self.timestamp(),
                    },
                )
            record[field_name] = paths

        for field_name, capture_phase in (
            ("pre_state_record_paths", "PRE_STATE"),
            ("first_post_state_record_paths", "FIRST_POST_STATE"),
            ("second_post_state_record_paths", "SECOND_POST_STATE"),
        ):
            paths = []
            for table_name in runtime.CASE_SNAPSHOT_TABLES[case.case_id]:
                table_token = table_name.replace(".", "_")
                relative = (
                    f"cases/{case.case_id}/{capture_phase.lower()}_{table_token}.json"
                )
                paths.append(relative)
                command_id = self.command_id()
                snapshot = runtime.build_snapshot_state_record(
                    case_id=case.case_id,
                    capture_phase=capture_phase,
                    table_name=table_name,
                    rows=[],
                    query_sha256=runtime.sha256_bytes(
                        runtime.generate_snapshot_query(table_name).encode("utf-8")
                    ),
                    command_id=command_id,
                    source_stdout_path=f"commands/{command_id}/stdout.txt",
                    evidence_mode="LIVE_DISPOSABLE_SQLSERVER",
                    sql_server_version="SQL Server 2022 synthetic unit-test fixture",
                    captured_at=self.timestamp(),
                )
                self._write_snapshot_command_pair(evidence_root, snapshot)
                self._write_case_support_record(evidence_root, relative, snapshot)
            record[field_name] = paths

        for field_name, run_name in (
            ("first_state_diff_record", "FIRST"),
            ("second_state_diff_record", "SECOND"),
        ):
            relative = f"cases/{case.case_id}/{run_name.lower()}_diff.json"
            record[field_name] = relative
            before_paths = list(
                record[
                    "pre_state_record_paths"
                    if run_name == "FIRST"
                    else "first_post_state_record_paths"
                ]
            )
            after_paths = list(
                record[
                    "first_post_state_record_paths"
                    if run_name == "FIRST"
                    else "second_post_state_record_paths"
                ]
            )
            pairs = []
            table_diffs = []
            for table_name, before_path, after_path in zip(
                runtime.CASE_SNAPSHOT_TABLES[case.case_id],
                before_paths,
                after_paths,
                strict=True,
            ):
                before_snapshot = strict_load(evidence_root / before_path)
                after_snapshot = strict_load(evidence_root / after_path)
                pairs.append(
                    {
                        "table_name": table_name,
                        "before_snapshot_record": before_path,
                        "after_snapshot_record": after_path,
                        "before_snapshot_sha256": before_snapshot["canonical_json_sha256"],
                        "after_snapshot_sha256": after_snapshot["canonical_json_sha256"],
                        "changed": False,
                    }
                )
                table_diffs.append(
                    {
                        "table_name": table_name,
                        "stable_key_columns": list(runtime.TABLE_CATALOG[table_name].key_columns),
                        "before_sha256": before_snapshot["canonical_json_sha256"],
                        "after_sha256": after_snapshot["canonical_json_sha256"],
                        "added": [],
                        "removed": [],
                        "updated": [],
                        "changed_row_count": 0,
                    }
                )
            self._write_case_support_record(
                evidence_root,
                relative,
                {
                    "schema_version": "1.1",
                    "artifact_type": "STATE_DIFF",
                    "case_id": case.case_id,
                    "record_type": "STATE_DIFF",
                    "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
                    "live_sql_server_observation": True,
                    "run": run_name,
                    "record_state": "FINAL",
                    "evidence_complete": True,
                    "before_snapshot_paths": before_paths,
                    "after_snapshot_paths": after_paths,
                    "snapshot_pairs": pairs,
                    "table_diffs": table_diffs,
                    "total_changed_rows": 0,
                    "state_changed": False,
                    "created_at_utc": self.timestamp(),
                },
            )

        self._write_submitted_script_command_pair(
            evidence_root,
            str(record["first_run_command_record"]),
            operation="submitted-script-first",
        )
        self._write_submitted_script_command_pair(
            evidence_root,
            str(record["second_run_command_record"]),
            operation="submitted-script-second",
        )
        self._refresh_case_supporting_paths(record)
        command_support = sorted(
            path.relative_to(evidence_root).as_posix()
            for path in (evidence_root / "commands").rglob("*.json")
        )
        record["supporting_artifact_paths"] = list(
            dict.fromkeys([*record["supporting_artifact_paths"], *command_support])
        )
        return record

    def test_case_runtime_matched_bundle_is_complete_and_valid(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            record = self._materialize_matched_case_bundle(Path(temporary))
            self.assert_valid(record)
            runtime.validate_case_runtime_evidence_bundle(record, Path(temporary))

    def test_sqlcmd_identity_control_environment_provenance_is_fixed_but_truthful(self) -> None:
        allowed = sorted(runtime.FUTURE_DOCKER_HOST_ENV_ALLOWLIST)
        mutations = {
            "missing_required_base": [name for name in allowed if name != "PATH"],
            "unknown_name": sorted([*allowed, "CLIENT_PRIVATE_ID"]),
            "sql_server_credential_name": sorted([*allowed, "MSSQL_SA_PASSWORD"]),
            "duplicate": [*allowed, allowed[-1]],
            "noncanonical_order": list(reversed(allowed)),
        }
        for name, environment_names in mutations.items():
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temporary:
                evidence_root = Path(temporary)
                record = self._materialize_matched_case_bundle(evidence_root)
                identity = strict_load(
                    evidence_root / str(record["sqlcmd_identity_record"])
                )
                command_path = (
                    evidence_root
                    / "commands"
                    / str(identity["probe_command_id"])
                    / "command.json"
                )
                self._mutate_json(
                    command_path,
                    lambda item, values=environment_names: item.update(
                        {"environment_variable_names": values}
                    ),
                )
                with self.assertRaises(runtime.EvidencePersistenceError):
                    runtime.validate_case_runtime_evidence_bundle(
                        record, evidence_root
                    )

    def test_error_comparison_replays_full_block_scoped_case09_and_case10_signatures(
        self,
    ) -> None:
        samples = {
            "case_09": (
                b"Msg 547, Level 16, State 0, Server synthetic, Line 1\n"
                b'The INSERT statement conflicted with the FOREIGN KEY constraint "FK_ChildItems_ParentItems". '
                b'The conflict occurred in database "ProdGuardValidation", table "dbo.ParentItems", column \'ParentItemId\'.\n'
            ),
            "case_10": (
                b"Msg 2627, Level 14, State 1, Server synthetic, Line 2\n"
                b"Violation of PRIMARY KEY constraint 'PK_ReleaseAudit'. Cannot insert duplicate key in object 'dbo.ReleaseAudit'. "
                b"The duplicate key value is (1001).\n"
            ),
        }
        for case_id, stderr in samples.items():
            with self.subTest(case_id=case_id):
                comparison = runtime.build_expected_sql_error_comparison(
                    case_id, stderr
                )
                self.assertEqual("MATCHED", comparison["comparison_status"])
                record = {
                    "schema_version": "1.1",
                    "artifact_type": "EXPECTED_SQL_ERROR_COMPARISON",
                    "record_type": "EXPECTED_SQL_ERROR_COMPARISON",
                    "evidence_mode": "LIVE_DISPOSABLE_SQLSERVER",
                    "live_sql_server_observation": True,
                    "record_state": "FINAL",
                    "evidence_complete": True,
                    "case_id": case_id,
                    "run": "FIRST",
                    **comparison,
                    "command_record": "commands/cmd-000001-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/command.json",
                    "result_record": "commands/cmd-000001-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/result.json",
                    "created_at_utc": self.timestamp(),
                }
                runtime.validate_runtime_record(record)

        split_across_blocks = (
            b"Msg 547, Level 16, State 0, Server synthetic, Line 1\n"
            b"The INSERT statement conflicted with a constraint.\n"
            b"Msg 999, Level 16, State 0, Server synthetic, Line 2\n"
            b"FK_ChildItems_ParentItems dbo.ParentItems ParentItemId\n"
        )
        self.assertEqual(
            "MISMATCHED",
            runtime.build_expected_sql_error_comparison(
                "case_09", split_across_blocks
            )["comparison_status"],
        )

    def test_complete_bundle_rejects_condition_diff_binding_and_submitted_argv_drift(
        self,
    ) -> None:
        mutators = (
            (
                "condition",
                lambda root, record: self._mutate_json(
                    root / record["precondition_record_paths"][0],
                    lambda item: item.update({"observed_value": 999}),
                ),
            ),
            (
                "state_diff",
                lambda root, record: self._mutate_json(
                    root / record["first_state_diff_record"],
                    lambda item: item["table_diffs"][0].update(
                        {"changed_row_count": 1}
                    ),
                ),
            ),
            (
                "binding_order",
                lambda _root, record: record["submitted_script_binding_records"].reverse(),
            ),
            (
                "submitted_argv",
                lambda root, record: self._mutate_json(
                    root / record["first_run_command_record"],
                    lambda item: item["sanitized_argv"].__setitem__(
                        -1, f"{runtime.FUTURE_CONTAINER_ROOT}/cases/case_02/submitted.sql"
                    ),
                ),
            ),
        )
        for name, mutate in mutators:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temporary:
                evidence_root = Path(temporary)
                record = self._materialize_matched_case_bundle(evidence_root)
                mutate(evidence_root, record)
                with self.assertRaises(runtime.EvidencePersistenceError):
                    runtime.validate_case_runtime_evidence_bundle(
                        record, evidence_root
                    )

    @staticmethod
    def _mutate_json(path: Path, mutate: object) -> None:
        record = strict_load(path)
        mutate(record)  # type: ignore[operator]
        runtime.AtomicJsonStore().atomic_write_json(path, record)

    def test_case_runtime_rejects_fixed_artifact_hash_drift(self) -> None:
        record = self.case_runtime_record(classification="MATCHED")
        record["script_sha256"] = "0" * 64
        with self.assertRaises(runtime.EvidencePersistenceError):
            runtime.validate_runtime_record(record)

    def test_case_runtime_rejects_expected_observation_drift(self) -> None:
        record = self.case_runtime_record(classification="MATCHED")
        record["expected_runtime_observations"] = ["UNIT_TEST_DRIFT"]
        with self.assertRaises(runtime.EvidencePersistenceError):
            runtime.validate_runtime_record(record)

    def test_case_runtime_rejects_offline_matched_claim(self) -> None:
        record = self.case_runtime_record(classification="MATCHED")
        record["evidence_mode"] = "OFFLINE_TEST"
        record["live_sql_server_observation"] = False
        with self.assertRaises(runtime.EvidencePersistenceError):
            runtime.validate_runtime_record(record)

    def test_case_runtime_mismatched_requires_complete_retained_mismatch(self) -> None:
        record = self.case_runtime_record(classification="MATCHED")
        record["runtime_classification"] = "MISMATCHED"
        record["observed_runtime_observations"] = ["RETAINED_UNIT_TEST_MISMATCH"]
        runtime.validate_runtime_record(record)

        record["observed_runtime_observations"] = record[
            "expected_runtime_observations"
        ]
        with self.assertRaises(runtime.EvidencePersistenceError):
            runtime.validate_runtime_record(record)

    def test_case_runtime_matched_allows_expected_non_idempotency_defect(self) -> None:
        record = self.case_runtime_record(classification="MATCHED")
        case = next(
            item
            for item in runtime.FixedCorpusCatalog.load_fixed()
            if item.case_id == "case_07"
        )
        truth = runtime.read_strict_json(case.ground_truth_path)
        expected = [
            item["kind"]
            for item in truth["execution"]["expected_runtime_observations"]
        ]
        record.update(
            {
                "case_id": case.case_id,
                "script_sha256": runtime.sha256_bytes(case.script_path.read_bytes()),
                "seed_sha256": runtime.sha256_bytes(case.seed_path.read_bytes()),
                "contract_sha256": runtime.sha256_bytes(case.contract_path.read_bytes()),
                "ground_truth_sha256": runtime.sha256_bytes(
                    case.ground_truth_path.read_bytes()
                ),
                "expected_runtime_observations": expected,
                "observed_runtime_observations": expected,
                "idempotency_result": "MISMATCHED",
            }
        )
        runtime.validate_runtime_record(record)

        record["idempotency_result"] = "MATCHED"
        with self.assertRaises(runtime.EvidencePersistenceError):
            runtime.validate_runtime_record(record)

    def test_case_runtime_bundle_rejects_broken_completed_and_blocking_references(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            evidence_root = Path(temporary)
            record = self._materialize_matched_case_bundle(evidence_root)
            record["sqlcmd_identity_record"] = "identity/missing.json"
            self._refresh_case_supporting_paths(record)
            with self.assertRaises(runtime.EvidencePersistenceError):
                runtime.validate_case_runtime_evidence_bundle(record, evidence_root)

        with tempfile.TemporaryDirectory() as temporary:
            evidence_root = Path(temporary)
            record = self.case_runtime_record()
            self._write_case_support_record(
                evidence_root,
                str(record["blocking_command_record"]),
                {"case_id": "case_01", "record_type": "BLOCKING_COMMAND"},
            )
            with self.assertRaises(runtime.EvidencePersistenceError):
                runtime.validate_case_runtime_evidence_bundle(record, evidence_root)

    def test_case_runtime_schema_rejects_missing_completed_evidence(self) -> None:
        missing_values: dict[str, object] = {
            "sqlcmd_identity_record": None,
            "authentication_record": None,
            "sql_server_identity_record": None,
            "submitted_script_binding_records": [],
            "precondition_record_paths": [],
            "pre_state_record_paths": [],
            "first_run_command_record": None,
            "first_post_state_record_paths": [],
            "first_postcondition_record_paths": [],
            "first_state_diff_record": None,
            "second_run_command_record": None,
            "second_post_state_record_paths": [],
            "second_postcondition_record_paths": [],
            "second_state_diff_record": None,
        }
        for field_name, missing_value in missing_values.items():
            with self.subTest(field_name=field_name):
                record = self.case_runtime_record(classification="MATCHED")
                record[field_name] = missing_value
                with self.assertRaises(runtime.EvidencePersistenceError):
                    runtime.validate_runtime_record(record)

    def test_schema_is_valid_draft7(self) -> None:
        Draft7Validator.check_schema(self.schema)

    def test_readiness_records_are_strict_and_semantically_distinct(self) -> None:
        attempt = self.readiness_attempt_record()
        summary = self.readiness_result_record()
        self.assert_valid(attempt)
        self.assert_valid(summary)
        runtime.validate_runtime_record(attempt)
        runtime.validate_runtime_record(summary)
        retained_stdout = {**attempt, "stdout_byte_count": 17}
        runtime.validate_runtime_record(retained_stdout)

        contradictory_attempts = (
            {**attempt, "interpretation": "NOT_READY"},
            {**attempt, "stderr_byte_count": 1},
            {**attempt, "interpretation": "FAILURE"},
        )
        for changed in contradictory_attempts:
            with self.subTest(attempt=changed), self.assertRaises(
                runtime.EvidencePersistenceError
            ):
                runtime.validate_runtime_record(changed)

        traversal = copy.deepcopy(summary)
        traversal["attempt_record_paths"] = ["../attempt-001.json"]
        traversal["ready_attempt_record"] = "../attempt-001.json"
        self.assert_invalid(traversal)

        timeout = copy.deepcopy(summary)
        timeout.update(
            {
                "status": "READINESS_TIMEOUT",
                "failure_classification": "READINESS_TIMEOUT",
                "ready_attempt_record": None,
            }
        )
        with self.assertRaises(runtime.EvidencePersistenceError):
            runtime.validate_runtime_record(timeout)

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
            self.case_runtime_record(),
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
