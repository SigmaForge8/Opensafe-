
"""Tests for the OpenSafe Bubblewrap sandbox module."""

from unittest.mock import patch

import pytest

from opensafe.sandbox import (
    SANDBOX_DOCUMENT,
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
    """The sandbox runner must execute the built command."""

    document = tmp_path / "sample.txt"
    document.write_text("OpenSafe test")

    mock_build.return_value = ["/usr/bin/bwrap", "--", "/bin/cat"]
    run_in_sandbox(document, ["/bin/cat"])

    mock_run.assert_called_once_with(
        ["/usr/bin/bwrap", "--", "/bin/cat"],
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
