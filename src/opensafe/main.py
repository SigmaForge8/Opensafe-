"""
OpenSafe command-line application entry point.

This module currently provides basic application information.
Document sandbox functionality will be added in later milestones.
"""

import argparse

from opensafe import __version__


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

    return parser


def main(argv=None):
    """Run the OpenSafe command-line application."""

    parser = build_parser()

    # Parse the supplied command-line arguments.
    parser.parse_args(argv)

    # Until document-opening functionality is implemented,
    # display the available application options.
    parser.print_help()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
