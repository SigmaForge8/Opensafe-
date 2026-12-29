"""
OpenSafe sandbox module.

Uses Bubblewrap for isolation and systemd cgroups
for aggregate resource enforcement.
"""

import shutil
import subprocess
import sys
import uuid

from dataclasses import dataclass
from pathlib import Path


SANDBOX_DOCUMENT = "/document.txt"


@dataclass(frozen=True)
class ResourceLimits:
    """Per-process and aggregate sandbox resource limits."""

    cpu_seconds: int = 10
    memory_bytes: int = 512 * 1024 * 1024
    timeout_seconds: int = 60

    cpu_quota_percent: int = 50
    memory_max_bytes: int = 512 * 1024 * 1024
    memory_swap_max_bytes: int = 0
    tasks_max: int = 32

    def __post_init__(self):
        positive_values = {
            "CPU limit": self.cpu_seconds,
            "Memory limit": self.memory_bytes,
            "Timeout": self.timeout_seconds,
            "CPU quota": self.cpu_quota_percent,
            "Aggregate memory limit": self.memory_max_bytes,
            "Tasks limit": self.tasks_max,
        }

        for name, value in positive_values.items():
            if type(value) is not int or value <= 0:
                raise ValueError(f"{name} must be a positive integer.")

        if self.cpu_quota_percent > 1000:
            raise ValueError("CPU quota must not exceed 1000 percent.")

        if (
            type(self.memory_swap_max_bytes) is not int
            or self.memory_swap_max_bytes < 0
        ):
            raise ValueError(
                "Memory swap limit must be a non-negative integer."
            )


def build_sandbox_command(document_path, program):
    """Build the Bubblewrap isolation command."""

    bwrap_path = shutil.which("bwrap")

    if not bwrap_path:
        raise FileNotFoundError("Bubblewrap (bwrap) is not installed.")

    document = Path(document_path).expanduser().resolve(strict=True)

    if not document.is_file():
        raise ValueError("The selected document is not a regular file.")

    if (
        not isinstance(program, (list, tuple))
        or not program
        or not all(isinstance(arg, str) and arg for arg in program)
    ):
        raise ValueError("Program must contain non-empty string arguments.")

    return [
        bwrap_path,
        "--ro-bind", "/usr", "/usr",
        "--ro-bind", "/lib", "/lib",
        "--ro-bind", "/lib64", "/lib64",
        "--ro-bind", "/etc/ld.so.cache", "/etc/ld.so.cache",
        "--ro-bind", "/etc/ssl/certs", "/etc/ssl/certs",
        "--symlink", "usr/bin", "/bin",
        "--ro-bind", str(document), SANDBOX_DOCUMENT,
        "--proc", "/proc",
        "--dev", "/dev",
        "--tmpfs", "/tmp",
        "--remount-ro", "/",
        "--unshare-user",
        "--unshare-pid",
        "--unshare-net",
        "--die-with-parent",
        "--new-session",
        "--chdir", "/",
        "--",
        *program,
    ]


def _build_systemd_command(command, limits, unit_name):
    """Wrap the sandbox command in an aggregate-limited systemd scope."""

    launcher = Path(__file__).with_name("_launcher.py").resolve()

    return [
        shutil.which("systemd-run") or "/usr/bin/systemd-run",
        "--user",
        "--scope",
        f"--unit={unit_name}",
        "--collect",
        f"--property=CPUQuota={limits.cpu_quota_percent}%",
        f"--property=MemoryMax={limits.memory_max_bytes}",
        f"--property=MemorySwapMax={limits.memory_swap_max_bytes}",
        f"--property=TasksMax={limits.tasks_max}",
        sys.executable,
        str(launcher),
        str(limits.cpu_seconds),
        str(limits.memory_bytes),
        "--",
        *command,
    ]



def _stop_scope(unit_name):
    """Stop a systemd scope and verify that it is no longer active."""

    systemctl = shutil.which("systemctl") or "/usr/bin/systemctl"
    scope = f"{unit_name}.scope"

    stop_command = [
        systemctl, "--user", "stop", scope,
    ]

    kill_command = [
        systemctl,
        "--user",
        "kill",
        "--kill-whom=all",
        "--signal=KILL",
        scope,
    ]

    status_command = [
        systemctl, "--user", "is-active", scope,
    ]

    def run_systemctl(command):
        """Run systemctl with a bounded timeout."""
        try:
            return subprocess.run(
                command,
                check=False,
                capture_output=True,
                text=True,
                timeout=10,
            )
        except subprocess.TimeoutExpired:
            return None

    def scope_is_stopped():
        """Return True only when systemd confirms an inactive or failed scope."""
        result = run_systemctl(status_command)

        if result is None:
            return False

        return result.stdout.strip() in {"inactive", "failed"}

    # Attempt normal termination, then verify the actual scope state.
    run_systemctl(stop_command)

    if scope_is_stopped():
        return

    # Normal termination was not confirmed. Force termination.
    run_systemctl(kill_command)
    retry_result = run_systemctl(stop_command)

    # Verify termination after forced cleanup.
    if scope_is_stopped():
        return

    detail = (
        retry_result.stderr.strip()
        if retry_result is not None
        else "Retry stop operation timed out."
    )

    raise RuntimeError(
        f"Failed to confirm termination of systemd scope {scope}. "
        f"{detail}"
    )



def run_in_sandbox(document_path, program, limits=None):
    """
    Execute the sandbox inside a resource-limited systemd scope.

    The timeout stops the complete scope, including child processes.
    """

    active_limits = limits or ResourceLimits()
    command = build_sandbox_command(document_path, program)

    unit_name = f"opensafe-{uuid.uuid4().hex[:12]}"

    systemd_command = _build_systemd_command(
        command,
        active_limits,
        unit_name,
    )

    process = subprocess.Popen(
        systemd_command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    try:
        stdout, stderr = process.communicate(
            timeout=active_limits.timeout_seconds
        )

    except subprocess.TimeoutExpired as timeout_error:
        cleanup_error = None

        # First, attempt to stop every process in the systemd scope.
        try:
            _stop_scope(unit_name)
        except Exception as exc:
            cleanup_error = exc

        # Ensure the systemd-run client itself cannot remain stuck.
        if process.poll() is None:
            process.kill()

        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired as exc:
            cleanup_error = cleanup_error or exc

        # Close our pipe handles. Do not wait indefinitely for child-held pipes.
        for stream in (process.stdout, process.stderr):
            if stream is not None:
                stream.close()

        if cleanup_error is not None:
            raise RuntimeError(
                f"Sandbox timed out and cleanup was not fully confirmed: "
                f"{cleanup_error}"
            ) from cleanup_error

        raise timeout_error

    return subprocess.CompletedProcess(
        systemd_command,
        process.returncode,
        stdout,
        stderr,
    )
