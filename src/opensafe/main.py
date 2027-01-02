"""
OpenSafe command-line application entry point.

Validates documents and launches TXT documents
inside the Bubblewrap sandbox.
"""

import argparse
import subprocess
import sys

from opensafe import __version__
from opensafe.validator import open_validated_document
from opensafe.sandbox import run_in_sandbox


def build_parser():
    """Create and configure the command-line parser."""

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

    if not args.document:
        parser.print_help()
        return 0

    with open_validated_document(args.document) as validation:
        (
            is_valid,
            message,
            document_path,
            document_fd,
            document_info,
        ) = validation

        print(f"\nOpenSafe: {message}")

        if not is_valid:
            return 1

        print(f"Selected document: {document_path}")

        if document_path.suffix.lower() == ".txt":
            print("\nStarting TXT document in sandbox...\n")

            try:
                result = run_in_sandbox(
                    document_path,
                    ["/bin/cat", "/document.txt"],
                    document_fd=document_fd,
                    document_info=document_info,
                )

            except (
                OSError,
                RuntimeError,
                subprocess.TimeoutExpired,
            ) as error:
                print(f"Sandbox execution failed: {error}")
                return 1

            if result.stdout:
                print(result.stdout, end="")

            if result.stderr:
                print(result.stderr, file=sys.stderr, end="")

            return result.returncode

        print("PDF sandbox viewing is not implemented yet.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
