"""
OpenSafe command-line application entry point.

This module handles command-line arguments and document validation.
"""

import argparse

from opensafe import __version__
from opensafe.validator import validate_document


def build_parser():
    """Create and configure the OpenSafe command-line argument parser."""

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

    # Parse the supplied command-line arguments.
    args = parser.parse_args(argv)

    # Display help when no document is provided.
    if not args.document:
        parser.print_help()
        return 0

    # Validate the selected document.
    is_valid, message, document_path = validate_document(args.document)

    print(f"\nOpenSafe: {message}")

    if is_valid:
        print(f"Selected document: {document_path}")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
