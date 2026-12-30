"""Tests for the OpenSafe resource-limit launcher."""

import subprocess
import sys
from pathlib import Path


LAUNCHER = (
    Path(__file__).parent.parent
    / "src"
    / "opensafe"
    / "_launcher.py"
)


def test_launcher_applies_resource_limits():
    """Executed programs must inherit the configured limits."""

    result = subprocess.run(
        [
            sys.executable,
            str(LAUNCHER),
            "5",
            "268435456",
            "--",
            sys.executable,
            "-c",
            (
                "import resource; "
                "print(resource.getrlimit(resource.RLIMIT_CPU)); "
                "print(resource.getrlimit(resource.RLIMIT_AS))"
            ),
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert "(5, 6)" in result.stdout
    assert "(268435456, 268435456)" in result.stdout


def test_launcher_rejects_invalid_cpu_limit():
    """Invalid CPU limits must be rejected."""

    result = subprocess.run(
        [sys.executable, str(LAUNCHER), "invalid", "268435456", "--", "/bin/true"],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 2


def test_launcher_rejects_zero_memory_limit():
    """Zero memory limits must be rejected."""

    result = subprocess.run(
        [sys.executable, str(LAUNCHER), "5", "0", "--", "/bin/true"],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 2


def test_launcher_rejects_missing_command():
    """A command must be provided."""

    result = subprocess.run(
        [sys.executable, str(LAUNCHER), "5", "268435456", "--"],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 2


def test_launcher_handles_missing_executable():
    """A missing executable must produce a clean error."""

    result = subprocess.run(
        [
            sys.executable,
            str(LAUNCHER),
            "5",
            "268435456",
            "--",
            "/opensafe/nonexistent-program",
        ],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 2
    assert "failed to execute" in result.stderr
    assert "FileNotFoundError" not in result.stderr
    assert "Traceback" not in result.stderr


def test_launcher_handles_resource_limit_failure():
    """Failure to apply resource limits must produce a clean error."""

    result = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import runpy, resource, sys; "
                "resource.setrlimit = lambda *args: "
                "(_ for _ in ()).throw(OSError('test failure')); "
                "sys.argv = ['_launcher.py', '5', '268435456', "
                "'--', '/bin/true']; "
                f"runpy.run_path({str(LAUNCHER)!r}, run_name='__main__')"
            ),
        ],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 2
    assert "failed to apply resource limits" in result.stderr
    assert "Traceback" not in result.stderr


def test_launcher_handles_overflowing_resource_limit():
    """An unsupported resource limit must produce a clean error."""

    result = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import runpy, resource, sys; "
                "resource.setrlimit = lambda *args: "
                "(_ for _ in ()).throw(OverflowError('test overflow')); "
                "sys.argv = ['_launcher.py', '5', '268435456', "
                "'--', '/bin/true']; "
                f"runpy.run_path({str(LAUNCHER)!r}, run_name='__main__')"
            ),
        ],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 2
    assert "failed to apply resource limits" in result.stderr
    assert "Traceback" not in result.stderr
