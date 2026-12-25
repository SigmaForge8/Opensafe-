"""Tests for the OpenSafe Bubblewrap sandbox module."""

from unittest.mock import patch

import pytest
from opensafe.sandbox import (
    SANDBOX_DOCUMENT,
    ResourceLimits,
    build_sandbox_command,
    run_in_sandbox,
)



def test_build_command_includes_read_only_document(tmp_path):
    """The selected document must be mounted read-only."""

    document = tmp_path / "sample.txt"
    document.write_text("OpenSafe test")

    command = build_sandbox_command(document, ["/bin/cat", SANDBOX_DOCUMENT])

    assert "--ro-bind" in command
    assert str(document.resolve()) in command
    assert SANDBOX_DOCUMENT in command



def test_build_command_enables_isolation(tmp_path):
    """Required namespaces and process isolation must be enabled."""

    document = tmp_path / "sample.txt"
    document.write_text("OpenSafe test")

    command = build_sandbox_command(document, ["/bin/cat", SANDBOX_DOCUMENT])

    assert "--unshare-user" in command
    assert "--unshare-pid" in command
    assert "--unshare-net" in command
    assert "--die-with-parent" in command
    assert "--new-session" in command


def test_build_command_remounts_root_read_only(tmp_path):
    """The sandbox root filesystem must be read-only."""

    document = tmp_path / "sample.txt"
    document.write_text("OpenSafe test")

    command = build_sandbox_command(document, ["/bin/cat", SANDBOX_DOCUMENT])

    assert "--remount-ro" in command

    remount_index = command.index("--remount-ro")
    assert command[remount_index + 1] == "/"



def test_build_command_creates_writable_tmpfs(tmp_path):
    """The sandbox must provide a separate temporary filesystem."""

    document = tmp_path / "sample.txt"
    document.write_text("OpenSafe test")

    command = build_sandbox_command(document, ["/bin/cat", SANDBOX_DOCUMENT])

    assert "--tmpfs" in command

    tmpfs_index = command.index("--tmpfs")
    assert command[tmpfs_index + 1] == "/tmp"



def test_build_command_rejects_missing_document(tmp_path):
    """A missing document must not be passed to Bubblewrap."""

    document = tmp_path / "missing.txt"

    with pytest.raises(FileNotFoundError):
        build_sandbox_command(document, ["/bin/cat", SANDBOX_DOCUMENT])



def test_build_command_rejects_empty_program(tmp_path):
    """An empty program must be rejected."""

    document = tmp_path / "sample.txt"
    document.write_text("OpenSafe test")

    with pytest.raises(ValueError):
        build_sandbox_command(document, [])


@patch("opensafe.sandbox.subprocess.run")
@patch("opensafe.sandbox.build_sandbox_command")
def test_run_in_sandbox_calls_subprocess(
    mock_build, mock_run, tmp_path
):
    """The sandbox runner must execute the command with resource limits."""

    document = tmp_path / "sample.txt"
    document.write_text("OpenSafe test")

    mock_build.return_value = ["/usr/bin/bwrap", "--", "/bin/cat"]

    run_in_sandbox(document, ["/bin/cat"])

    # Confirm the sandbox command was executed.
    mock_run.assert_called_once()

    args, kwargs = mock_run.call_args

    assert args == (["/usr/bin/bwrap", "--", "/bin/cat"],)
    assert kwargs["check"] is False
    assert kwargs["capture_output"] is True
    assert kwargs["text"] is True
    assert kwargs["timeout"] == 60

    # Confirm that CPU and memory limits are configured.
    assert callable(kwargs["preexec_fn"])

# ---------------- Resource Limit Tests ----------------



def test_default_resource_limits():
    """Default CPU, memory, and timeout limits must be configured."""

    limits = ResourceLimits()

    assert limits.cpu_seconds == 10
    assert limits.memory_bytes == 512 * 1024 * 1024
    assert limits.timeout_seconds == 60


@pytest.mark.parametrize(
    "cpu_seconds,memory_bytes,timeout_seconds",
    [
        (0, 512 * 1024 * 1024, 60),
        (-1, 512 * 1024 * 1024, 60),
        (10, 0, 60),
        (10, -1, 60),
        (10, 512 * 1024 * 1024, 0),
        (10, 512 * 1024 * 1024, -1),
    ],
)
def test_resource_limits_reject_invalid_values(
    cpu_seconds, memory_bytes, timeout_seconds
):
    """Zero and negative resource limits must be rejected."""

    with pytest.raises(ValueError):
        ResourceLimits(
            cpu_seconds=cpu_seconds,
            memory_bytes=memory_bytes,
            timeout_seconds=timeout_seconds,
        )


@pytest.mark.parametrize(
    "cpu_seconds,memory_bytes,timeout_seconds",
    [
        (10.5, 512 * 1024 * 1024, 60),
        (10, 512.5 * 1024 * 1024, 60),
        (10, 512 * 1024 * 1024, 60.5),
        (True, 512 * 1024 * 1024, 60),
    ],
)
def test_resource_limits_reject_non_integer_values(
    cpu_seconds, memory_bytes, timeout_seconds
):
    """Resource limits must use integers, not floats or booleans."""

    with pytest.raises(ValueError):
        ResourceLimits(
            cpu_seconds=cpu_seconds,
            memory_bytes=memory_bytes,
            timeout_seconds=timeout_seconds,
        )



def test_custom_resource_limits_are_used(tmp_path):
    """Custom timeout must be passed to the subprocess runner."""

    document = tmp_path / "sample.txt"
    document.write_text("OpenSafe test")

    custom_limits = ResourceLimits(
        cpu_seconds=5,
        memory_bytes=256 * 1024 * 1024,
        timeout_seconds=20,
    )

    with patch("opensafe.sandbox.subprocess.run") as mock_run:
        with patch(
            "opensafe.sandbox.build_sandbox_command"
        ) as mock_build:

            mock_build.return_value = [
                "/usr/bin/bwrap",
                "--",
                "/bin/cat",
            ]

            run_in_sandbox(
                document,
                ["/bin/cat"],
                limits=custom_limits,
            )

            mock_run.assert_called_once()

            _, kwargs = mock_run.call_args

            assert kwargs["timeout"] == 20
            assert callable(kwargs["preexec_fn"])
