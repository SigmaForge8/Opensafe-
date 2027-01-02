"""
OpenSafe document validation module.

Validates documents through an opened file descriptor
to protect against pathname replacement during processing.
"""

import os
import stat

from contextlib import contextmanager
from pathlib import Path


SUPPORTED_EXTENSIONS = {".pdf", ".txt"}
MAX_FILE_SIZE = 50 * 1024 * 1024


@contextmanager
def open_validated_document(file_path):
    """
    Open and validate a document using one file descriptor.

    The descriptor remains open until the caller exits
    the context manager.
    """

    descriptor = None
    result = None

    try:
        if not file_path:
            result = (
                False,
                "No document path was provided.",
                None,
                None,
                None,
            )
        else:
            document = Path(file_path).expanduser()
            flags = os.O_RDONLY | os.O_CLOEXEC | os.O_NONBLOCK

            try:
                descriptor = os.open(document, flags)
            except FileNotFoundError:
                result = (
                    False,
                    "Document does not exist.",
                    None,
                    None,
                    None,
                )

            if descriptor is not None:
                file_info = os.fstat(descriptor)

                if not stat.S_ISREG(file_info.st_mode):
                    result = (
                        False,
                        "The selected path is not a regular file.",
                        None,
                        None,
                        None,
                    )
                elif document.suffix.lower() not in SUPPORTED_EXTENSIONS:
                    result = (
                        False,
                        "Unsupported document format. Use PDF or TXT.",
                        None,
                        None,
                        None,
                    )
                elif file_info.st_size > MAX_FILE_SIZE:
                    result = (
                        False,
                        "Document exceeds the 50 MB size limit.",
                        None,
                        None,
                        None,
                    )
                else:
                    result = (
                        True,
                        "Document passed basic validation.",
                        document.absolute(),
                        descriptor,
                        file_info,
                    )

    except (OSError, RuntimeError, ValueError, TypeError) as error:
        result = (
            False,
            f"Unable to validate document: {error}",
            None,
            None,
            None,
        )

    try:
        yield result
    finally:
        if descriptor is not None:
            os.close(descriptor)


def validate_document(file_path):
    """
    Validate a document and return the traditional
    (is_valid, message, document_path) result.
    """

    with open_validated_document(file_path) as result:
        is_valid, message, document_path, _, _ = result
        return is_valid, message, document_path
