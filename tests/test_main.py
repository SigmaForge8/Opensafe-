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

def test_valid_document_argument(tmp_path, capsys):
    """Verify that the CLI accepts a valid TXT document."""

    document = tmp_path / "sample.txt"
    document.write_text("OpenSafe CLI integration test")

    result = main([str(document)])

    captured = capsys.readouterr()

    assert result == 0
    assert "Document passed basic validation." in captured.out
    assert str(document.resolve()) in captured.out


def test_invalid_document_argument(tmp_path, capsys):
    """Verify that the CLI rejects a missing document."""

    document = tmp_path / "missing.txt"

    result = main([str(document)])

    captured = capsys.readouterr()

    assert result == 1
    assert "Document does not exist." in captured.out


def test_unsupported_document_argument(tmp_path, capsys):
    """Verify that the CLI rejects unsupported document formats."""

    document = tmp_path / "sample.docx"
    document.write_text("Unsupported document")

    result = main([str(document)])

    captured = capsys.readouterr()

    assert result == 1
    assert "Unsupported document format" in captured.out
