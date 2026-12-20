"""Read the platform's ``{"error": {"code", "message"}}`` envelope from raw bytes.

The OpenAPI document declares only ``200`` responses, so the generator has no
schema for error bodies: a 400 comes back as ``Response.parsed is None`` (or as
``errors.UnexpectedStatus`` carrying the raw bytes). There is no generated type
to decode into, and this example deliberately does not hand-write one, so the
envelope is read as plain JSON and checked field by field at runtime.
"""

from __future__ import annotations

import json


def read_error_fields(content: bytes) -> tuple[str, str] | None:
    """Return ``(error.code, error.message)`` from ``content``, or ``None``.

    ``None`` means the body is not JSON or does not have the expected shape.
    """
    try:
        document: object = json.loads(content)
    except ValueError:
        return None
    if not isinstance(document, dict):
        return None
    error: object = document.get("error")
    if not isinstance(error, dict):
        return None
    code: object = error.get("code")
    message: object = error.get("message")
    if not isinstance(code, str) or not isinstance(message, str):
        return None
    return code, message
