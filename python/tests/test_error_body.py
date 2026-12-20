from __future__ import annotations

import pytest

from i6_example.error_body import read_error_fields


def test_reads_platform_error_envelope() -> None:
    body = b'{"error":{"code":"bad_request","message":"repeat must be between 1 and 100, got 0"}}'
    assert read_error_fields(body) == ("bad_request", "repeat must be between 1 and 100, got 0")


def test_reads_non_ascii_message() -> None:
    body = '{"error":{"code":"x","message":"héllo 👋"}}'.encode()
    assert read_error_fields(body) == ("x", "héllo 👋")


@pytest.mark.parametrize(
    "body",
    [
        b"",
        b"not json",
        b"[]",
        b'{"error":"bad"}',
        b'{"error":{"code":1,"message":"m"}}',
        b'{"error":{"code":"c"}}',
        b'{"message":"no envelope"}',
    ],
)
def test_rejects_other_shapes(body: bytes) -> None:
    assert read_error_fields(body) is None
