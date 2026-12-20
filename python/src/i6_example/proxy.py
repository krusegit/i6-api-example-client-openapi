"""Proxy URL resolution and the HTTP/2 cleartext (h2c) transport settings.

The i6 proxy speaks HTTP/2 over cleartext with *prior knowledge* only: an
HTTP/1.1 request (the httpx default) is answered with ``505 HTTP Version Not
Supported``. ``http1=False, http2=True`` makes the client open the connection
with the HTTP/2 preface directly, which needs the ``h2`` package (installed via
the ``http2`` extra).
"""

from __future__ import annotations

import argparse
import os
from typing import Any

PROXY_ENV_VAR = "I6_PROXY_URL"
DEFAULT_PROXY_URL = "http://127.0.0.1:8080"


def default_proxy_url() -> str:
    """Return ``$I6_PROXY_URL`` if set and non-empty, else the default URL."""
    return os.environ.get(PROXY_ENV_VAR) or DEFAULT_PROXY_URL


def add_proxy_argument(parser: argparse.ArgumentParser) -> None:
    """Add the shared ``--proxy URL`` option to ``parser``."""
    parser.add_argument(
        "--proxy",
        metavar="URL",
        default=default_proxy_url(),
        help=f"i6 proxy base URL (default: ${PROXY_ENV_VAR} or {DEFAULT_PROXY_URL})",
    )


def h2c_httpx_args() -> dict[str, Any]:
    """Return client keyword arguments that force HTTP/2 with prior knowledge."""
    return {"http1": False, "http2": True}
