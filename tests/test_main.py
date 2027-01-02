
"""Automated tests for the OpenSafe command-line application."""

import os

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

    descriptor_info = {}

    def sandbox_spy(document_path, program, document_fd=None, document_info=None):
        descriptor_info["stat"] = os.fstat(document_fd)
        descriptor_info["document_info"] = document_info
        return mock_result

    with patch(
        "opensafe.main.run_in_sandbox",
        side_effect=sandbox_spy,
    ) as mock_sandbox:

        result = main([str(document)])

    captured = capsys.readouterr()

    assert result == 0
    assert "Document passed basic validation." in captured.out
    assert "Starting TXT document in sandbox" in captured.out
    assert "OpenSafe CLI integration test" in captured.out

    mock_sandbox.assert_called_once()
    call_args = mock_sandbox.call_args

    assert call_args.args == (
        document.absolute(),
        ["/bin/cat", "/document.txt"],
    )
    descriptor = call_args.kwargs["document_fd"]
    document_info = call_args.kwargs["document_info"]

    assert isinstance(descriptor, int)
    assert descriptor_info["stat"].st_ino == document_info.st_ino
    assert descriptor_info["stat"].st_dev == document_info.st_dev
    assert descriptor_info["document_info"].st_size == len(
        "OpenSafe CLI integration test"
    )

    with pytest.raises(OSError):
        os.fstat(descriptor)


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
