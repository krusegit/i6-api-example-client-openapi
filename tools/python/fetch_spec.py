"""Download each ``<proxy>/<api>/openapi.json`` into ``openapi/<api>.openapi.json``.

The proxy serves compact JSON. The committed snapshot is the same document
pretty-printed reproducibly: key order kept as served, two-space indent,
non-ASCII kept as UTF-8, LF line endings, one trailing newline.

Usage (from tools/python/): uv run fetch_spec.py [--proxy URL]
"""

import argparse
import json
import os
import sys
from pathlib import Path

import httpx2

APIS = ("echo-alpha", "echo-beta")
OPENAPI_DIR = Path(__file__).resolve().parents[2] / "openapi"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Snapshot <proxy>/<api>/openapi.json per API."
    )
    parser.add_argument(
        "--proxy",
        metavar="URL",
        default=os.environ.get("I6_PROXY_URL") or "http://127.0.0.1:8080",
        help="i6 proxy base URL (default: $I6_PROXY_URL, else http://127.0.0.1:8080)",
    )
    proxy = parser.parse_args().proxy.rstrip("/")
    # h2c: the proxy speaks only HTTP/2 with prior knowledge.
    with httpx2.Client(http1=False, http2=True, timeout=10.0) as client:
        for api in APIS:
            url = f"{proxy}/{api}/openapi.json"
            try:
                response = client.get(url).raise_for_status()
                document = json.loads(response.content)
            except (httpx2.HTTPError, ValueError) as exc:
                print(f"fetch-spec: {url}: {exc}", file=sys.stderr)
                return 1
            snapshot = (
                json.dumps(document, indent=2, ensure_ascii=False) + "\n"
            ).encode()
            path = OPENAPI_DIR / f"{api}.openapi.json"
            path.write_bytes(snapshot)  # bytes: no CRLF translation on Windows
            print(f"fetch-spec: wrote {len(snapshot)} bytes from {url} to {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
