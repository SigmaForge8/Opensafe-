"""
OpenSafe document validation module.

This module checks whether a selected document meets the
basic requirements before it is passed to the sandbox.
"""

import os
from pathlib import Path


# File extensions currently supported by OpenSafe.
SUPPORTED_EXTENSIONS = {".pdf", ".txt"}

# Maximum accepted document size: 50 MB.
MAX_FILE_SIZE = 50 * 1024 * 1024


def validate_document(file_path):
    """
    Validate a document before sandbox processing.

    Checks:
    1. The path is not empty.
    2. The document exists.
    3. The path points to a regular file.
    4. The extension is supported.
    5. The document is readable.
    6. The document does not exceed the size limit.

    Returns:
        tuple: (is_valid, message, document_path)
    """

    # Reject an empty or missing path.
    if not file_path:
        return False, "No document path was provided.", None

    try:
        # Convert the supplied path into a Path object.
        document = Path(file_path).expanduser()

        # Check whether the document exists.
        if not document.exists():
            return False, "Document does not exist.", None

        # Reject directories and other non-regular files.
        if not document.is_file():
            return False, "The selected path is not a regular file.", None

        # Check the document extension.
        if document.suffix.lower() not in SUPPORTED_EXTENSIONS:
            return False, "Unsupported document format. Use PDF or TXT.", None

        # Check whether the current user can read the document.
        if not os.access(document, os.R_OK):
            return False, "Document is not readable by the current user.", None

        # Check the document size.
        if document.stat().st_size > MAX_FILE_SIZE:
            return False, "Document exceeds the 50 MB size limit.", None

        # Return the resolved path after successful validation.
        return True, "Document passed basic validation.", document.resolve()

    except (OSError, RuntimeError, ValueError, TypeError) as error:
        # Handle filesystem errors without crashing the application.
        return False, f"Unable to validate document: {error}", None
