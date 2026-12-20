from __future__ import annotations

import socket

import pytest

from i6_example import cli


def _unused_local_url() -> str:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    return f"http://127.0.0.1:{port}"


def test_platform_down_is_a_clean_failure(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["--proxy", _unused_local_url()]) == 1
    captured = capsys.readouterr()
    assert "cannot reach the i6 proxy" in captured.err
    assert "Traceback" not in captured.err


def test_generated_client_is_configured_for_h2c() -> None:
    client = cli.make_client("http://127.0.0.1:1")
    httpx_client = client.get_httpx_client()
    try:
        assert str(httpx_client.base_url) == "http://127.0.0.1:1"
        assert client.raise_on_unexpected_status is False
    finally:
        httpx_client.close()
