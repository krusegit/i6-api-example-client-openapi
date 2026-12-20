from __future__ import annotations

import socket
from pathlib import Path

import pytest

from i6_example import fetch_spec
from i6_example.proxy import DEFAULT_PROXY_URL, PROXY_ENV_VAR, default_proxy_url, h2c_httpx_args


def test_default_proxy_url_without_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(PROXY_ENV_VAR, raising=False)
    assert default_proxy_url() == DEFAULT_PROXY_URL


def test_default_proxy_url_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(PROXY_ENV_VAR, "http://example.test:1234")
    assert default_proxy_url() == "http://example.test:1234"


def test_empty_env_falls_back_to_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(PROXY_ENV_VAR, "")
    assert default_proxy_url() == DEFAULT_PROXY_URL


def test_h2c_prior_knowledge_settings() -> None:
    assert h2c_httpx_args() == {"http1": False, "http2": True}


def test_spec_url_strips_trailing_slash() -> None:
    assert fetch_spec.spec_url("http://127.0.0.1:8080/") == "http://127.0.0.1:8080/openapi.json"


def _unused_local_url() -> str:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    return f"http://127.0.0.1:{port}"


def test_fetch_spec_reports_unreachable_proxy(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    output = tmp_path / "spec.json"
    code = fetch_spec.main(["--proxy", _unused_local_url(), "--output", str(output)])
    assert code == 1
    assert not output.exists()
    assert "cannot fetch" in capsys.readouterr().err


def test_format_snapshot_is_pretty_utf8_with_trailing_newline() -> None:
    body = '{"b":1,"a":{"x":"héllo 👋"},"c":[]}'.encode()
    expected = '{\n  "b": 1,\n  "a": {\n    "x": "héllo 👋"\n  },\n  "c": []\n}\n'.encode()
    assert fetch_spec.format_snapshot(body) == expected
