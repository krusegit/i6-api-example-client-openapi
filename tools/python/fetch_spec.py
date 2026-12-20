"""Download each ``<proxy>/<api>/openapi.json`` into ``openapi/<api>.openapi.json``.

The proxy serves compact JSON. The committed snapshot is the same document
pretty-printed reproducibly: key order kept as served, two-space indent,
non-ASCII kept as UTF-8, LF line endings, one trailing newline.

The request carries ``Host: <authority>`` (default ``localhost:8443``, the
documented proxy address). The proxy builds each document's ``servers`` URL
from the request's authority, so the snapshots do not depend on the address
the proxy was actually reached at.

Usage (from tools/python/): uv run fetch_spec.py [--proxy URL] [--authority HOST:PORT]
"""

import argparse
import json
import os
import sys
from pathlib import Path

import httpx2

APIS = ("echo-alpha", "echo-beta")
SNAPSHOT_AUTHORITY = "localhost:8443"
OPENAPI_DIR = Path(__file__).resolve().parents[2] / "openapi"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Snapshot <proxy>/<api>/openapi.json per API."
    )
    parser.add_argument(
        "--proxy",
        metavar="URL",
        default=os.environ.get("I6_BASE_URL") or "https://localhost:8443",
        help="i6 proxy base URL (default: $I6_BASE_URL, else https://localhost:8443)",
    )
    parser.add_argument(
        "--authority",
        metavar="HOST:PORT",
        default=SNAPSHOT_AUTHORITY,
        help=f"Host header sent, which the proxy puts into `servers` (default: {SNAPSHOT_AUTHORITY})",
    )
    args = parser.parse_args()
    proxy = args.proxy.rstrip("/")
    # Plain httpx2 defaults: HTTPS (trusting $SSL_CERT_FILE) or cleartext HTTP/1.1.
    with httpx2.Client(timeout=10.0, headers={"Host": args.authority}) as client:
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
            print(
                f"fetch-spec: wrote {len(snapshot)} bytes from {url}"
                f" (Host: {args.authority}) to {path}"
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
