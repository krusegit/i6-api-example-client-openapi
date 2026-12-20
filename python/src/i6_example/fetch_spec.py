"""``fetch-spec``: download ``<proxy>/openapi.json`` and store a snapshot.

The proxy serves compact JSON. The committed snapshot is the same document
pretty-printed in a fixed, reproducible form (see ``format_snapshot``) so that
diffs between snapshots are readable: key order is kept as served, two-space
indent, non-ASCII kept as UTF-8, LF line endings, one trailing newline.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import httpx2

from i6_example.paths import SPEC_PATH
from i6_example.proxy import add_proxy_argument, h2c_httpx_args

SPEC_ROUTE = "/openapi.json"
TIMEOUT_SECONDS = 10.0


def spec_url(proxy: str) -> str:
    """Return the OpenAPI document URL for a proxy base URL."""
    return proxy.rstrip("/") + SPEC_ROUTE


def format_snapshot(body: bytes) -> bytes:
    """Return the canonical snapshot bytes for a served OpenAPI JSON body."""
    document = json.loads(body)
    return (json.dumps(document, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def download_spec(proxy: str) -> bytes:
    """GET the OpenAPI document over h2c and return the raw body bytes.

    Raises ``httpx2.HTTPError`` on transport failures and non-2xx statuses.
    """
    with httpx2.Client(timeout=TIMEOUT_SECONDS, **h2c_httpx_args()) as client:
        response = client.get(spec_url(proxy))
        response.raise_for_status()
        return response.content


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="fetch-spec",
        description="Snapshot the unified OpenAPI document served by the i6 proxy.",
    )
    add_proxy_argument(parser)
    parser.add_argument(
        "--output",
        type=Path,
        default=SPEC_PATH,
        help=f"file to write (default: {SPEC_PATH})",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point for ``uv run fetch-spec``."""
    args = _parse_args(argv)
    url = spec_url(args.proxy)
    try:
        body = download_spec(args.proxy)
    except httpx2.HTTPError as exc:
        print(f"fetch-spec: cannot fetch {url}: {exc}", file=sys.stderr)
        return 1
    try:
        snapshot = format_snapshot(body)
    except ValueError as exc:
        print(f"fetch-spec: {url} did not return JSON: {exc}", file=sys.stderr)
        return 1
    output: Path = args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    # Bytes, not text mode: no CRLF translation on Windows.
    output.write_bytes(snapshot)
    print(f"fetch-spec: wrote {len(snapshot)} bytes from {url} to {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
