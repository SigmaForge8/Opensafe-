
"""Automated tests for the OpenSafe command-line application."""

from subprocess import CompletedProcess
from unittest.mock import patch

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
    """Verify that a valid TXT document launches in the sandbox."""

    document = tmp_path / "sample.txt"
    document.write_text("OpenSafe CLI integration test")

    mock_result = CompletedProcess(
        args=[],
        returncode=0,
        stdout="OpenSafe CLI integration test\n",
        stderr="",
    )

    with patch(
        "opensafe.main.run_in_sandbox",
        return_value=mock_result,
    ) as mock_sandbox:

        result = main([str(document)])

    captured = capsys.readouterr()

    assert result == 0
    assert "Document passed basic validation." in captured.out
    assert "Starting TXT document in sandbox" in captured.out
    assert "OpenSafe CLI integration test" in captured.out

    mock_sandbox.assert_called_once_with(
        document.resolve(),
        ["/bin/cat", "/document.txt"],
    )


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
