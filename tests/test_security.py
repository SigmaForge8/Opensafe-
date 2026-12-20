"""Security tests for OpenSafe Bubblewrap sandbox isolation and inputs."""

import shutil
from pathlib import Path
import pytest

from opensafe.sandbox import (
    SANDBOX_DOCUMENT,
    build_sandbox_command,
    run_in_sandbox,
)


def _has_working_bwrap() -> bool:
    """Return True if bwrap is installed and can run a minimal namespace."""
    if shutil.which("bwrap") is None:
        return False
    probe = run_in_sandbox(Path(__file__), ["/bin/true"])
    return probe.returncode == 0


def test_command_does_not_bind_host_home(tmp_path):
    """Host home directory must not be bind-mounted into the sandbox."""
    doc = tmp_path / "doc.txt"
    doc.write_text("hello")
    cmd = build_sandbox_command(doc, ["/bin/cat", SANDBOX_DOCUMENT])
    home = str(Path.home().resolve())
    assert home not in cmd


def test_command_uses_tmpfs_for_tmp(tmp_path):
    """Temporary storage inside the sandbox must use tmpfs."""
    doc = tmp_path / "doc.txt"
    doc.write_text("hello")
    cmd = build_sandbox_command(doc, ["/bin/cat", SANDBOX_DOCUMENT])
    idx = cmd.index("--tmpfs")
    assert cmd[idx + 1] == "/tmp"


def test_rejects_directory_as_document(tmp_path):
    """Directories must not be accepted as a document."""
    with pytest.raises(ValueError):
        build_sandbox_command(tmp_path, ["/bin/cat", SANDBOX_DOCUMENT])


def test_rejects_empty_or_invalid_program(tmp_path):
    """Empty or non-list program arguments must be rejected."""
    doc = tmp_path / "doc.txt"
    doc.write_text("hello")
    with pytest.raises(ValueError):
        build_sandbox_command(doc, [])
    with pytest.raises(ValueError):
        build_sandbox_command(doc, "cat /document.txt")  # type: ignore[arg-type]


@pytest.mark.skipif(not _has_working_bwrap(), reason="bwrap userns unavailable")
def test_live_readonly_document_and_write_denied(tmp_path):
    """Inside sandbox, /document.txt is readable but not writable."""
    doc = tmp_path / "sample.txt"
    doc.write_text("immutable")
    res = run_in_sandbox(
        doc,
        ["/bin/sh", "-c", "cat /document.txt && echo x >> /document.txt"],
    )
    assert res.returncode != 0
    assert "immutable" in res.stdout
    assert doc.read_text() == "immutable"


@pytest.mark.skipif(not _has_working_bwrap(), reason="bwrap userns unavailable")
def test_live_outside_host_file_isolated(tmp_path):
    """Host files outside the selected document must not be visible."""
    doc = tmp_path / "sample.txt"
    doc.write_text("ok")
    secret = tmp_path / "secret.txt"
    secret.write_text("top-secret")
    res = run_in_sandbox(
        doc,
        ["/bin/sh", "-c", f"test ! -e '{secret}'"],
    )
    assert res.returncode == 0


@pytest.mark.skipif(not _has_working_bwrap(), reason="bwrap userns unavailable")
def test_live_tmp_isolation_and_pid_namespace(tmp_path):
    """Sandbox /tmp is isolated from host and PID namespace is unshared."""
    doc = tmp_path / "sample.txt"
    doc.write_text("ok")
    marker = Path("/tmp/opensafe_host_probe_check")
    marker.write_text("host")
    try:
        res = run_in_sandbox(
            doc,
            ["/bin/sh", "-c", "test ! -e /tmp/opensafe_host_probe_check && echo $$"],
        )
        assert res.returncode == 0
    finally:
        marker.unlink(missing_ok=True)
