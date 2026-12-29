"""
OpenSafe resource-limit launcher.

Applies per-process resource limits and then
executes the requested sandbox command.
"""

import os
import resource
import sys


def main():
    """Apply resource limits and execute the sandbox command."""

    arguments = sys.argv[1:]

    if len(arguments) < 4 or arguments[2] != "--":
        print(
            "Usage: _launcher.py CPU_SECONDS MEMORY_BYTES -- COMMAND [ARGS...]",
            file=sys.stderr,
        )
        return 2

    try:
        cpu_seconds = int(arguments[0])
        memory_bytes = int(arguments[1])
    except ValueError:
        print("Resource limits must be integers.", file=sys.stderr)
        return 2

    if cpu_seconds <= 0 or memory_bytes <= 0:
        print("Resource limits must be positive.", file=sys.stderr)
        return 2

    command = arguments[3:]

    if not command or not command[0]:
        print("A command must be provided.", file=sys.stderr)
        return 2

    # Apply per-process CPU limit.
    resource.setrlimit(
        resource.RLIMIT_CPU,
        (cpu_seconds, cpu_seconds + 1),
    )

    # Apply per-process virtual address-space limit.
    resource.setrlimit(
        resource.RLIMIT_AS,
        (memory_bytes, memory_bytes),
    )

    # Replace this launcher with Bubblewrap.
    os.execvp(command[0], command)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
