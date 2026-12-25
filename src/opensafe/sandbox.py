"""
OpenSafe sandbox module.

This module uses Bubblewrap to run a program inside
an isolated Linux environment with restricted document access.
"""

import resource
import shutil
import subprocess

from dataclasses import dataclass
from pathlib import Path


# Location of the document inside the sandbox.
SANDBOX_DOCUMENT = "/document.txt"


@dataclass(frozen=True)
class ResourceLimits:
    """Resource limits for sandbox execution."""

    cpu_seconds: int = 10
    memory_bytes: int = 512 * 1024 * 1024
    timeout_seconds: int = 60

    def __post_init__(self):
        """Reject invalid resource-limit values."""

        values = {
            "CPU limit": self.cpu_seconds,
            "Memory limit": self.memory_bytes,
            "Timeout": self.timeout_seconds,
        }

        for name, value in values.items():
            if type(value) is not int or value <= 0:
                raise ValueError(f"{name} must be a positive integer.")


def _apply_limits(limits: ResourceLimits):
    """Create a function that applies limits to the child process."""

    def _set_limits():
        # CPU soft limit: send SIGXCPU when the limit is reached.
        # Hard limit: allow one additional CPU second before SIGKILL.
        resource.setrlimit(
            resource.RLIMIT_CPU,
            (limits.cpu_seconds, limits.cpu_seconds + 1),
        )

        # Restrict the process virtual address space.
        resource.setrlimit(
            resource.RLIMIT_AS,
            (limits.memory_bytes, limits.memory_bytes),
        )

    return _set_limits


def build_sandbox_command(document_path, program):
    """
    Build the Bubblewrap command.

    The selected document is mounted read-only.
    The host home directory is not mounted.
    The sandbox root filesystem is remounted read-only.
    """

    # Find the Bubblewrap executable.
    bwrap_path = shutil.which("bwrap")

    if not bwrap_path:
        raise FileNotFoundError("Bubblewrap (bwrap) is not installed.")

    # Resolve the document's absolute path.
    document = Path(document_path).expanduser().resolve(strict=True)

    if not document.is_file():
        raise ValueError("The selected document is not a regular file.")

    if (
        not isinstance(program, (list, tuple))
        or not program
        or not all(isinstance(arg, str) and arg for arg in program)
    ):
        raise ValueError("Program must contain non-empty string arguments.")

    # Build the isolated environment command.
    command = [
        bwrap_path,

        # Read-only system directories required to run programs.
        "--ro-bind", "/usr", "/usr",
        "--ro-bind", "/lib", "/lib",
        "--ro-bind", "/lib64", "/lib64",

        # Expose required system files.
        "--ro-bind", "/etc/ld.so.cache", "/etc/ld.so.cache",
        "--ro-bind", "/etc/ssl/certs", "/etc/ssl/certs",

        # Provide the /bin path inside the sandbox.
        "--symlink", "usr/bin", "/bin",

        # Expose only the selected document, read-only.
        "--ro-bind", str(document), SANDBOX_DOCUMENT,

        # Create isolated system resources.
        "--proc", "/proc",
        "--dev", "/dev",
        "--tmpfs", "/tmp",

        # Make the sandbox root filesystem read-only.
        "--remount-ro", "/",

        # Enable namespaces.
        "--unshare-user",
        "--unshare-pid",
        "--unshare-net",

        # Process isolation.
        "--die-with-parent",
        "--new-session",

        # Set the sandbox working directory.
        "--chdir", "/",

        # Run the requested program.
        "--",
        *program,
    ]

    return command


def run_in_sandbox(
    document_path,
    program,
    limits: ResourceLimits | None = None,
):
    """
    Run a program inside the Bubblewrap sandbox.

    CPU and memory limits are applied to the child process.
    The timeout is enforced by subprocess.run().

    Raises subprocess.TimeoutExpired if execution exceeds the timeout.
    """

    command = build_sandbox_command(document_path, program)

    active_limits = limits or ResourceLimits()

    return subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
        timeout=active_limits.timeout_seconds,
        preexec_fn=_apply_limits(active_limits),
    )
