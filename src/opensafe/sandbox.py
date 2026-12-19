"""
OpenSafe sandbox module.

This module uses Bubblewrap to run a program inside
an isolated Linux environment with restricted document access.
"""

import shutil
import subprocess

from dataclasses import dataclass
import resource


@dataclass(frozen=True)
class ResourceLimits:
    cpu_seconds: int = 10
    memory_bytes: int = 512 * 1024 * 1024
    timeout_seconds: int = 60


def _apply_limits(limits: ResourceLimits):
    def _set_limits():
        resource.setrlimit(resource.RLIMIT_CPU, (limits.cpu_seconds, limits.cpu_seconds))
        resource.setrlimit(resource.RLIMIT_AS, (limits.memory_bytes, limits.memory_bytes))
    return _set_limits
from pathlib import Path


# Location of the document inside the sandbox.
SANDBOX_DOCUMENT = "/document.txt"


def build_sandbox_command(document_path, program):
    """
    Build the Bubblewrap command.

    The selected document is mounted read-only.
    The host home directory is not mounted.
    """

    # Find the Bubblewrap executable.
    bwrap_path = shutil.which("bwrap")

    if not bwrap_path:
        raise FileNotFoundError("Bubblewrap (bwrap) is not installed.")

    # Resolve the document's absolute path.
    document = Path(document_path).expanduser().resolve(strict=True)

    if not document.is_file():
        raise ValueError("The selected document is not a regular file.")

    if not isinstance(program, (list, tuple)) or not program:
        raise ValueError("Program must be a non-empty list of arguments.")

    # Build the isolated environment command.
    command = [
        bwrap_path,

        # Read-only system directories required to run programs.
        "--ro-bind", "/usr", "/usr",
        "--ro-bind", "/lib", "/lib",
        "--ro-bind", "/lib64", "/lib64",
        # Expose only the library cache and trusted SSL certificates.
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


def run_in_sandbox(document_path, program, limits: ResourceLimits | None = None):
    """
    Run a program inside the Bubblewrap sandbox.

    Returns the completed subprocess result.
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
