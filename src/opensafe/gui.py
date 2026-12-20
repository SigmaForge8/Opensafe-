"""Graphical interface for OpenSafe sandboxed document viewing."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from opensafe.sandbox import SANDBOX_DOCUMENT, run_in_sandbox


@dataclass(frozen=True)
class GuiActionResult:
    """Result of a GUI validation or sandbox viewing action."""

    ok: bool
    message: str
    content: str = ""


def _resolve_validator() -> Callable[[Path], object] | None:
    """Best-effort lookup of existing document validator if present."""
    try:
        from opensafe import validator  # type: ignore

        for attr in ("validate_document", "validate_file", "validate_path"):
            fn = getattr(validator, attr, None)
            if callable(fn):
                return fn
    except Exception:
        return None
    return None


def prepare_document_view(document_path: str | Path) -> GuiActionResult:
    """Validate a selected document and run it inside the Bubblewrap sandbox."""
    raw = str(document_path).strip()
    if not raw:
        return GuiActionResult(ok=False, message="Please select a document first.")

    path = Path(raw).expanduser()
    if not path.exists() or not path.is_file():
        return GuiActionResult(ok=False, message="Selected path is not an existing file.")

    if path.suffix.lower() != ".txt":
        return GuiActionResult(
            ok=False,
            message="Currently only .txt files are supported for sandboxed viewing.",
        )

    validator_fn = _resolve_validator()
    if validator_fn is not None:
        try:
            validator_fn(path)
        except Exception as exc:
            return GuiActionResult(ok=False, message=f"Validation failed: {exc}")

    try:
        result = run_in_sandbox(path, ["/bin/cat", SANDBOX_DOCUMENT])
    except Exception as exc:
        return GuiActionResult(ok=False, message=f"Sandbox error: {exc}")

    if result.returncode != 0:
        err = (result.stderr or "Failed to read document inside sandbox.").strip()
        return GuiActionResult(ok=False, message=err)

    return GuiActionResult(
        ok=True,
        message=f"Opened safely (read-only): {path.name}",
        content=result.stdout,
    )


def launch_gui() -> None:
    """Launch the Tkinter GUI for OpenSafe."""
    import tkinter as tk
    from tkinter import filedialog, messagebox, scrolledtext

    root = tk.Tk()
    root.title("OpenSafe — Sandboxed Document Viewer")
    root.geometry("760x520")

    path_var = tk.StringVar()
    status_var = tk.StringVar(value="Select a .txt file to view inside Bubblewrap.")

    top = tk.Frame(root, padx=10, pady=10)
    top.pack(fill=tk.X)

    tk.Entry(top, textvariable=path_var).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))

    def browse() -> None:
        selected = filedialog.askopenfilename(
            title="Select document",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if selected:
            path_var.set(selected)
            status_var.set("Ready to open in sandbox.")

    def open_doc() -> None:
        res = prepare_document_view(path_var.get())
        status_var.set(res.message)
        text_area.configure(state=tk.NORMAL)
        text_area.delete("1.0", tk.END)
        if res.ok:
            text_area.insert(tk.END, res.content)
        else:
            messagebox.showwarning("OpenSafe", res.message)
        text_area.configure(state=tk.DISABLED)

    tk.Button(top, text="Browse", command=browse).pack(side=tk.LEFT, padx=(0, 6))
    tk.Button(top, text="View in Sandbox", command=open_doc).pack(side=tk.LEFT)

    tk.Label(root, textvariable=status_var, anchor="w", padx=10).pack(fill=tk.X)

    text_area = scrolledtext.ScrolledText(root, wrap=tk.WORD, state=tk.DISABLED, padx=10, pady=10)
    text_area.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    root.mainloop()
