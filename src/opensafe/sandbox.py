"""
OpenSafe sandbox module.

This module uses Bubblewrap to run a program inside
an isolated Linux environment with restricted document access.
"""

import shutil
import subprocess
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


def run_in_sandbox(document_path, program):
    """
    Run a program inside the Bubblewrap sandbox.

    Returns the completed subprocess result.
    """

    command = build_sandbox_command(document_path, program)

    return subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
        timeout=60,
    )
