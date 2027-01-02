
"""Tests for the OpenSafe Bubblewrap and systemd sandbox."""

import os
import stat
import subprocess

from unittest.mock import MagicMock, patch

import pytest

from opensafe.validator import open_validated_document

from opensafe.sandbox import (
    SANDBOX_DOCUMENT,
    ResourceLimits,
    _build_systemd_command,
    _stop_scope,
    build_sandbox_command,
    run_in_sandbox,
    _create_document_snapshot,
)


# ---------------- Bubblewrap command tests ----------------


def test_build_command_includes_read_only_document(tmp_path):
    document = tmp_path / "sample.txt"
    document.write_text("OpenSafe test")

    command = build_sandbox_command(
        document, ["/bin/cat", SANDBOX_DOCUMENT]
    )

    assert "--ro-bind" in command
    assert str(document.resolve()) in command
    assert SANDBOX_DOCUMENT in command


def test_build_command_enables_isolation(tmp_path):
    document = tmp_path / "sample.txt"
    document.write_text("OpenSafe test")

    command = build_sandbox_command(document, ["/bin/cat"])

    for option in (
        "--unshare-user",
        "--unshare-pid",
        "--unshare-net",
        "--die-with-parent",
        "--new-session",
    ):
        assert option in command


def test_build_command_remounts_root_read_only(tmp_path):
    document = tmp_path / "sample.txt"
    document.write_text("OpenSafe test")

    command = build_sandbox_command(document, ["/bin/cat"])

    index = command.index("--remount-ro")
    assert command[index + 1] == "/"


def test_build_command_creates_writable_tmpfs(tmp_path):
    document = tmp_path / "sample.txt"
    document.write_text("OpenSafe test")

    command = build_sandbox_command(document, ["/bin/cat"])

    index = command.index("--tmpfs")
    assert command[index + 1] == "/tmp"


def test_build_command_rejects_missing_document(tmp_path):
    with pytest.raises(FileNotFoundError):
        build_sandbox_command(
            tmp_path / "missing.txt", ["/bin/cat"]
        )


def test_build_command_rejects_empty_program(tmp_path):
    document = tmp_path / "sample.txt"
    document.write_text("OpenSafe test")

    with pytest.raises(ValueError):
        build_sandbox_command(document, [])


# ---------------- Resource limit tests ----------------


def test_default_resource_limits():
    limits = ResourceLimits()

    assert limits.cpu_seconds == 10
    assert limits.memory_bytes == 512 * 1024 * 1024
    assert limits.timeout_seconds == 60
    assert limits.cpu_quota_percent == 50
    assert limits.memory_max_bytes == 512 * 1024 * 1024
    assert limits.memory_swap_max_bytes == 0
    assert limits.tasks_max == 32


@pytest.mark.parametrize(
    "kwargs",
    [
        {"cpu_seconds": 0},
        {"cpu_seconds": -1},
        {"memory_bytes": 0},
        {"memory_bytes": -1},
        {"timeout_seconds": 0},
        {"timeout_seconds": -1},
        {"cpu_quota_percent": 0},
        {"cpu_quota_percent": -1},
        {"memory_max_bytes": 0},
        {"memory_max_bytes": -1},
        {"tasks_max": 0},
        {"tasks_max": -1},
        {"memory_swap_max_bytes": -1},
    ],
)
def test_resource_limits_reject_invalid_values(kwargs):
    with pytest.raises(ValueError):
        ResourceLimits(**kwargs)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"cpu_seconds": 10.5},
        {"memory_bytes": 512.5},
        {"timeout_seconds": 60.5},
        {"cpu_quota_percent": 50.5},
        {"memory_max_bytes": 512.5},
        {"memory_swap_max_bytes": 0.5},
        {"tasks_max": 32.5},
        {"cpu_seconds": True},
    ],
)
def test_resource_limits_reject_non_integer_values(kwargs):
    with pytest.raises(ValueError):
        ResourceLimits(**kwargs)


def test_resource_limits_reject_excessive_cpu_quota():
    with pytest.raises(ValueError, match="1000 percent"):
        ResourceLimits(cpu_quota_percent=1001)


def test_zero_swap_is_allowed():
    limits = ResourceLimits(memory_swap_max_bytes=0)
    assert limits.memory_swap_max_bytes == 0


# ---------------- systemd command tests ----------------


def test_systemd_command_contains_resource_limits():
    limits = ResourceLimits()

    command = _build_systemd_command(
        ["/usr/bin/bwrap", "--", "/bin/cat"],
        limits,
        "opensafe-test",
    )

    assert "--user" in command
    assert "--scope" in command
    assert "--collect" in command
    assert "--unit=opensafe-test" in command
    assert "--property=CPUQuota=50%" in command
    assert "--property=MemoryMax=536870912" in command
    assert "--property=MemorySwapMax=0" in command
    assert "--property=TasksMax=32" in command


def test_custom_systemd_limits_are_used():
    limits = ResourceLimits(
        cpu_seconds=5,
        memory_bytes=256 * 1024 * 1024,
        timeout_seconds=20,
        cpu_quota_percent=75,
        memory_max_bytes=384 * 1024 * 1024,
        memory_swap_max_bytes=64 * 1024 * 1024,
        tasks_max=16,
    )

    command = _build_systemd_command(
        ["/usr/bin/bwrap"],
        limits,
        "opensafe-custom",
    )

    assert "--property=CPUQuota=75%" in command
    assert "--property=MemoryMax=402653184" in command
    assert "--property=MemorySwapMax=67108864" in command
    assert "--property=TasksMax=16" in command
    assert "5" in command
    assert str(256 * 1024 * 1024) in command


# ---------------- Sandbox runner tests ----------------


@patch("opensafe.sandbox.subprocess.Popen")
@patch("opensafe.sandbox.build_sandbox_command")
def test_run_in_sandbox_uses_systemd_scope(
    mock_build, mock_popen, tmp_path
):
    document = tmp_path / "sample.txt"
    document.write_text("OpenSafe test")

    mock_build.return_value = [
        "/usr/bin/bwrap", "--", "/bin/cat"
    ]

    process = MagicMock()
    process.communicate.return_value = ("document output", "")
    process.returncode = 0
    mock_popen.return_value = process

    result = run_in_sandbox(document, ["/bin/cat"])

    mock_popen.assert_called_once()
    args, kwargs = mock_popen.call_args

    assert "--scope" in args[0]
    assert "--property=CPUQuota=50%" in args[0]
    assert "--property=MemoryMax=536870912" in args[0]
    assert "--property=MemorySwapMax=0" in args[0]
    assert "--property=TasksMax=32" in args[0]

    assert kwargs["stdout"] is not None
    assert kwargs["stderr"] is not None
    assert kwargs["text"] is True

    process.communicate.assert_called_once_with(timeout=60)

    assert result.returncode == 0
    assert result.stdout == "document output"


@patch("opensafe.sandbox.subprocess.Popen")
@patch("opensafe.sandbox.build_sandbox_command")
def test_custom_timeout_is_used(
    mock_build, mock_popen, tmp_path
):
    document = tmp_path / "sample.txt"
    document.write_text("OpenSafe test")

    mock_build.return_value = ["/usr/bin/bwrap"]

    process = MagicMock()
    process.communicate.return_value = ("", "")
    process.returncode = 0
    mock_popen.return_value = process

    limits = ResourceLimits(
        cpu_seconds=5,
        memory_bytes=256 * 1024 * 1024,
        timeout_seconds=20,
        cpu_quota_percent=75,
        memory_max_bytes=384 * 1024 * 1024,
        tasks_max=16,
    )

    run_in_sandbox(
        document,
        ["/bin/cat"],
        limits=limits,
    )

    process.communicate.assert_called_once_with(timeout=20)


@patch("opensafe.sandbox._stop_scope")
@patch("opensafe.sandbox.subprocess.Popen")
@patch("opensafe.sandbox.build_sandbox_command")
def test_timeout_stops_scope_and_kills_launcher(
    mock_build, mock_popen, mock_stop_scope, tmp_path
):
    document = tmp_path / "sample.txt"
    document.write_text("OpenSafe test")

    mock_build.return_value = ["/usr/bin/bwrap"]

    process = MagicMock()
    process.communicate.side_effect = (
        pytest.importorskip("subprocess").TimeoutExpired(
            cmd="systemd-run",
            timeout=5,
        )
    )
    process.poll.return_value = None
    mock_popen.return_value = process

    with pytest.raises(
        pytest.importorskip("subprocess").TimeoutExpired
    ):
        run_in_sandbox(
            document,
            ["/bin/sleep", "120"],
            limits=ResourceLimits(timeout_seconds=5),
        )

    mock_stop_scope.assert_called_once()
    process.kill.assert_called_once()
    process.wait.assert_called_once_with(timeout=5)
    process.stdout.close.assert_called_once()
    process.stderr.close.assert_called_once()
    process.communicate.assert_called_once()



# ---------------- Systemd scope cleanup tests ----------------


def completed(returncode=0, stdout="", stderr=""):
    return subprocess.CompletedProcess(
        args=["systemctl"],
        returncode=returncode,
        stdout=stdout,
        stderr=stderr,
    )


@patch("opensafe.sandbox.subprocess.run")
def test_stop_scope_verifies_successful_normal_stop(mock_run):
    mock_run.side_effect = [
        completed(),
        completed(returncode=3, stdout="inactive"),
    ]

    _stop_scope("opensafe-test")

    assert mock_run.call_count == 2
    assert mock_run.call_args_list[0].args[0][-2:] == [
        "stop", "opensafe-test.scope",
    ]
    assert mock_run.call_args_list[1].args[0][-2:] == [
        "is-active", "opensafe-test.scope",
    ]


@patch("opensafe.sandbox.subprocess.run")
def test_stop_scope_force_kills_if_successful_stop_remains_active(mock_run):
    mock_run.side_effect = [
        completed(),
        completed(returncode=0, stdout="active"),
        completed(),
        completed(),
        completed(returncode=3, stdout="inactive"),
    ]

    _stop_scope("opensafe-test")

    assert mock_run.call_count == 5
    kill_command = mock_run.call_args_list[2].args[0]

    assert "kill" in kill_command
    assert "--kill-whom=all" in kill_command
    assert "--signal=KILL" in kill_command


@patch("opensafe.sandbox.subprocess.run")
def test_stop_scope_uses_force_kill_when_stop_fails(mock_run):
    mock_run.side_effect = [
        completed(returncode=1, stderr="Stop failed"),
        completed(returncode=0, stdout="active"),
        completed(),
        completed(),
        completed(returncode=3, stdout="inactive"),
    ]

    _stop_scope("opensafe-test")

    assert mock_run.call_count == 5
    assert "kill" in mock_run.call_args_list[2].args[0]


@patch("opensafe.sandbox.subprocess.run")
def test_stop_scope_raises_if_scope_remains_active(mock_run):
    mock_run.side_effect = [
        completed(returncode=1, stderr="Stop failed"),
        completed(returncode=0, stdout="active"),
        completed(returncode=1, stderr="Kill failed"),
        completed(returncode=1, stderr="Retry failed"),
        completed(returncode=0, stdout="active"),
    ]

    with pytest.raises(RuntimeError, match="Failed to confirm termination"):
        _stop_scope("opensafe-test")


@patch("opensafe.sandbox.subprocess.run")
def test_stop_scope_uses_force_kill_when_initial_stop_times_out(mock_run):
    mock_run.side_effect = [
        subprocess.TimeoutExpired(cmd="systemctl stop", timeout=10),
        completed(returncode=0, stdout="active"),
        completed(),
        completed(),
        completed(returncode=3, stdout="inactive"),
    ]

    _stop_scope("opensafe-test")

    assert mock_run.call_count == 5
    assert "kill" in mock_run.call_args_list[2].args[0]


@patch("opensafe.sandbox.subprocess.run")
def test_stop_scope_raises_when_final_state_verification_times_out(mock_run):
    mock_run.side_effect = [
        completed(),
        subprocess.TimeoutExpired(cmd="systemctl is-active", timeout=10),
        completed(),
        completed(),
        subprocess.TimeoutExpired(cmd="systemctl is-active", timeout=10),
    ]

    with pytest.raises(RuntimeError, match="Failed to confirm termination"):
        _stop_scope("opensafe-test")


@patch("opensafe.sandbox.subprocess.run")
def test_stop_scope_rejects_unknown_final_state(mock_run):
    mock_run.side_effect = [
        completed(returncode=1, stderr="Stop failed"),
        completed(returncode=0, stdout="active"),
        completed(),
        completed(),
        completed(returncode=3, stdout="unknown"),
    ]

    with pytest.raises(RuntimeError, match="Failed to confirm termination"):
        _stop_scope("opensafe-test")


# ---------------- Document snapshot security tests ----------------


def test_snapshot_preserves_document_content_and_read_only_mode(tmp_path):
    """A snapshot must preserve content and have read-only permissions."""

    document = tmp_path / "sample.txt"
    snapshot = tmp_path / "snapshot.txt"
    expected = "OpenSafe snapshot security test"
    document.write_text(expected)

    with open_validated_document(document) as result:
        is_valid, _, _, descriptor, file_info = result
        assert is_valid is True

        _create_document_snapshot(
            descriptor, snapshot, expected_info=file_info
        )

    assert snapshot.read_text() == expected
    assert stat.S_IMODE(snapshot.stat().st_mode) == 0o400


def test_snapshot_uses_open_file_after_path_is_replaced(tmp_path):
    """Replacing the pathname must not replace the already-open document."""

    document = tmp_path / "sample.txt"
    replacement = tmp_path / "replacement.txt"
    snapshot = tmp_path / "snapshot.txt"

    document.write_text("ORIGINAL DOCUMENT")
    replacement.write_text("MALICIOUS REPLACEMENT")

    with open_validated_document(document) as result:
        is_valid, _, _, descriptor, file_info = result
        assert is_valid is True

        document.unlink()
        document.symlink_to(replacement)

        _create_document_snapshot(
            descriptor, snapshot, expected_info=file_info
        )

    assert snapshot.read_text() == "ORIGINAL DOCUMENT"
    assert snapshot.read_text() != replacement.read_text()


def test_snapshot_rejects_change_after_validation(tmp_path):
    """A document changed after validation must not be snapshotted."""

    document = tmp_path / "sample.txt"
    snapshot = tmp_path / "snapshot.txt"
    document.write_text("Original content")

    with open_validated_document(document) as result:
        is_valid, _, _, descriptor, file_info = result
        assert is_valid is True

        document.write_text("Changed after validation")

        with pytest.raises(
            RuntimeError,
            match="changed after validation",
        ):
            _create_document_snapshot(
                descriptor,
                snapshot,
                expected_info=file_info,
            )

    assert not snapshot.exists()


def test_snapshot_rejects_change_during_copy(tmp_path, monkeypatch):
    """A document modified during snapshot copying must be rejected."""

    import os

    document = tmp_path / "sample.txt"
    snapshot = tmp_path / "snapshot.txt"

    # Make the document larger than the 1 MB copy chunk.
    document.write_bytes(b"A" * (1024 * 1024 + 100))

    original_pread = os.pread
    changed = False

    def modify_document_after_first_read(fd, size, offset):
        nonlocal changed

        chunk = original_pread(fd, size, offset)

        if chunk and not changed:
            document.write_text("Changed during snapshot creation")
            changed = True

        return chunk

    monkeypatch.setattr(
        "opensafe.sandbox.os.pread",
        modify_document_after_first_read,
    )

    with open_validated_document(document) as result:
        is_valid, _, _, descriptor, file_info = result
        assert is_valid is True

        with pytest.raises(RuntimeError, match="changed"):
            _create_document_snapshot(
                descriptor,
                snapshot,
                expected_info=file_info,
            )

    assert changed is True
