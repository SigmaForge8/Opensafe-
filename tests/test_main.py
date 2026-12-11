"""Automated tests for the OpenSafe command-line application."""

import pytest

from opensafe import __version__
from opensafe.main import build_parser, main


def test_application_version():
    """Verify that the application has the expected initial version."""

    assert __version__ == "0.1.0"


def test_argument_parser_name():
    """Verify that the command-line application is named opensafe."""

    parser = build_parser()

    assert parser.prog == "opensafe"


def test_help_is_displayed_without_arguments(capsys):
    """Verify that OpenSafe displays help when no arguments are supplied."""

    result = main([])

    captured = capsys.readouterr()

    assert result == 0
    assert "OpenSafe - Linux document sandbox" in captured.out
    assert "--version" in captured.out


def test_version_argument(capsys):
    """Verify that the version option displays the application version."""

    with pytest.raises(SystemExit) as result:
        main(["--version"])

    captured = capsys.readouterr()

    assert result.value.code == 0
    assert "OpenSafe 0.1.0" in captured.out
