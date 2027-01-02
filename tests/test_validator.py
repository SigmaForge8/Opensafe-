"""Tests for OpenSafe document validation."""

import os

import pytest

from opensafe.validator import (
    validate_document,
    open_validated_document,
    MAX_FILE_SIZE,
)


def test_valid_text_document(tmp_path):
    """A normal TXT document should pass validation."""

    document = tmp_path / "sample.txt"
    document.write_text("OpenSafe test document")

    is_valid, message, path = validate_document(document)

    assert is_valid is True
    assert message == "Document passed basic validation."
    assert path == document.resolve()


def test_empty_path_is_rejected():
    """An empty path should be rejected."""

    is_valid, message, path = validate_document("")

    assert is_valid is False
    assert "No document path" in message
    assert path is None


def test_missing_file_is_rejected(tmp_path):
    """A file that does not exist should be rejected."""

    document = tmp_path / "missing.txt"

    is_valid, message, path = validate_document(document)

    assert is_valid is False
    assert "does not exist" in message
    assert path is None


def test_directory_is_rejected(tmp_path):
    """A directory should not be accepted as a document."""

    is_valid, message, path = validate_document(tmp_path)

    assert is_valid is False
    assert "regular file" in message
    assert path is None


def test_unsupported_extension_is_rejected(tmp_path):
    """An unsupported file extension should be rejected."""

    document = tmp_path / "sample.docx"
    document.write_text("Test content")

    is_valid, message, path = validate_document(document)

    assert is_valid is False
    assert "Unsupported document format" in message
    assert path is None


def test_file_over_size_limit_is_rejected(tmp_path):
    """A document larger than 50 MB should be rejected."""

    document = tmp_path / "large.txt"

    with document.open("wb") as file:
        file.truncate(MAX_FILE_SIZE + 1)

    is_valid, message, path = validate_document(document)

    assert is_valid is False
    assert "50 MB size limit" in message
    assert path is None


def test_pdf_extension_is_supported(tmp_path):
    """A PDF-extension file should pass basic path validation."""

    document = tmp_path / "sample.pdf"
    document.write_bytes(b"PDF test placeholder")

    is_valid, message, path = validate_document(document)

    assert is_valid is True
    assert path == document.resolve()


def test_uppercase_extension_is_supported(tmp_path):
    """An uppercase TXT extension should be accepted."""

    document = tmp_path / "sample.TXT"
    document.write_text("OpenSafe test document")

    is_valid, message, path = validate_document(document)

    assert is_valid is True
    assert path == document.resolve()


def test_invalid_path_type_is_rejected():
    """An integer supplied instead of a path should be rejected."""

    is_valid, message, path = validate_document(123)

    assert is_valid is False
    assert "Unable to validate document" in message
    assert path is None


def test_validated_document_descriptor_closes_after_context(tmp_path):
    """The validated file descriptor must close after leaving the context."""

    document = tmp_path / "sample.txt"
    document.write_text("OpenSafe descriptor test")

    with open_validated_document(document) as result:
        is_valid, message, path, descriptor, file_info = result

        assert is_valid is True
        assert file_info.st_size == len(
            "OpenSafe descriptor test"
        )

    with pytest.raises(OSError):
        os.fstat(descriptor)
