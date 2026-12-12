"""
OpenSafe command-line application entry point.

This module handles document validation and
launches TXT documents inside the Bubblewrap sandbox.
"""

import argparse
import subprocess
import sys

from opensafe import __version__
from opensafe.validator import validate_document
from opensafe.sandbox import run_in_sandbox


def build_parser():
    """Create and configure the OpenSafe command-line parser."""

    parser = argparse.ArgumentParser(
        prog="opensafe",
        description="OpenSafe - Linux document sandbox",
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"OpenSafe {__version__}",
    )

    parser.add_argument(
        "document",
        nargs="?",
        help="Path to the PDF or TXT document to validate.",
    )

    return parser


def main(argv=None):
    """Run the OpenSafe command-line application."""

    parser = build_parser()
    args = parser.parse_args(argv)

    # Display help when no document is provided.
    if not args.document:
        parser.print_help()
        return 0

    # Validate the selected document first.
    is_valid, message, document_path = validate_document(args.document)

    print(f"\nOpenSafe: {message}")

    if not is_valid:
        return 1

    print(f"Selected document: {document_path}")

    # TXT files are displayed inside the Bubblewrap sandbox.
    if document_path.suffix.lower() == ".txt":

        print("\nStarting TXT document in sandbox...\n")

        try:
            result = run_in_sandbox(
                document_path,
                ["/bin/cat", "/document.txt"],
            )

        except (OSError, subprocess.TimeoutExpired) as error:
            print(f"Sandbox execution failed: {error}")
            return 1

        # Display output produced inside the sandbox.
        if result.stdout:
            print(result.stdout, end="")

        if result.stderr:
            print(result.stderr, file=sys.stderr, end="")

        return result.returncode

    # PDF viewing will be implemented in a later stage.
    print("PDF sandbox viewing is not implemented yet.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
