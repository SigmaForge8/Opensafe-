"""Tests for OpenSafe GUI helper logic."""

from types import SimpleNamespace
from unittest.mock import patch

from opensafe.gui import prepare_document_view


def test_empty_path_rejected():
    res = prepare_document_view("   ")
    assert res.ok is False
    assert "select" in res.message.lower()


def test_non_txt_rejected(tmp_path):
    pdf = tmp_path / "sample.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    res = prepare_document_view(pdf)
    assert res.ok is False
    assert ".txt" in res.message


def test_prepare_document_view_reads_sandbox_output(tmp_path):
    doc = tmp_path / "note.txt"
    doc.write_text("safe content")
    fake_proc = SimpleNamespace(returncode=0, stdout="safe content", stderr="")

    with patch("opensafe.gui.run_in_sandbox", return_value=fake_proc) as mock_run:
        res = prepare_document_view(doc)

    assert res.ok is True
    assert res.content == "safe content"
    mock_run.assert_called_once()
