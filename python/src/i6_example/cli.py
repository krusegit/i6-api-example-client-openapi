"""``i6-example``: call both echo APIs through the generated client and verify.

Exit status: 0 when every check passed, 1 when any check failed or the proxy
could not be reached, 2 for command-line usage errors (argparse).
"""

from __future__ import annotations

import argparse
import io
import sys

import httpx2
from i6_api_client import Client, errors

from i6_example.proxy import add_proxy_argument, h2c_httpx_args
from i6_example.scenario import Report, run

TIMEOUT_SECONDS = 10.0


def make_client(proxy: str, *, raise_on_unexpected_status: bool = False) -> Client:
    """Build a generated ``Client`` that speaks HTTP/2 with prior knowledge.

    The generated client builds its ``httpx2.Client`` lazily and forwards
    ``httpx_args`` to it; that is the supported hook for ``http1=False,
    http2=True``. Without it every call gets ``505 HTTP Version Not Supported``.
    """
    return Client(
        base_url=proxy,
        timeout=httpx2.Timeout(TIMEOUT_SECONDS),
        httpx_args=h2c_httpx_args(),
        raise_on_unexpected_status=raise_on_unexpected_status,
    )


def _use_safe_console_encoding() -> None:
    """Avoid UnicodeEncodeError for non-ASCII output on legacy console code pages."""
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(errors="backslashreplace")


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="i6-example",
        description="Call echo-alpha and echo-beta through the i6 proxy and verify the results.",
    )
    add_proxy_argument(parser)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point for ``uv run i6-example``."""
    _use_safe_console_encoding()
    proxy: str = _parse_args(argv).proxy
    print(f"i6-example: proxy {proxy} (HTTP/2 cleartext, prior knowledge)", flush=True)
    report = Report()
    try:
        with (
            make_client(proxy) as client,
            make_client(proxy, raise_on_unexpected_status=True) as strict_client,
        ):
            run(report, client, strict_client)
    except httpx2.TransportError as exc:
        print(
            f"i6-example: cannot reach the i6 proxy at {proxy}: {exc}\n"
            "Is the platform running? Set --proxy or I6_PROXY_URL to its address.",
            file=sys.stderr,
        )
        return 1
    except (httpx2.HTTPError, errors.UnexpectedStatus, ValueError, KeyError) as exc:
        # ValueError/KeyError: a 200 body the generated from_dict could not decode.
        print(f"i6-example: unexpected failure: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    total = report.passed + report.failed
    if report.failed:
        print(f"{report.failed} of {total} checks FAILED")
        return 1
    print(f"All {total} checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
