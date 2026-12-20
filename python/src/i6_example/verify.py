"""Pure verification helpers: what the echo APIs are expected to return.

Nothing here touches the network, so every rule can be unit tested offline.
Each ``check_*`` function returns a list of human-readable problems; an empty
list means the response matched expectations.
"""

from __future__ import annotations

from collections.abc import Sequence

ECHO_ALPHA = "echo-alpha"
ECHO_BETA = "echo-beta"


def expected_echo_message(message: str, repeat: int) -> str:
    """Return ``message`` concatenated ``repeat`` times with no separator.

    In the spec, ``EchoResponse.message`` is "the message repeated ``repeated``
    times" and ``repeated`` is the integer count, not the repeated text.
    """
    return message * repeat


def expected_reversed(text: str, *, uppercase: bool) -> str:
    """Reverse ``text`` by Unicode code points, then optionally uppercase it.

    Python's ``str`` is a sequence of code points, so ``text[::-1]`` reverses
    code points (not bytes, not UTF-16 units, not grapheme clusters). The order
    matters: uppercasing can change the length (``"ß".upper() == "SS"``,
    ``"ﬁ".upper() == "FI"``), so reverse-then-uppercase differs from
    uppercase-then-reverse for such input.
    """
    reversed_text = text[::-1]
    return reversed_text.upper() if uppercase else reversed_text


def expected_char_count(text: str) -> int:
    """Return the number of Unicode code points in ``text``.

    The spec counts "Unicode scalar values"; for any ``str`` decoded from JSON
    text that is valid UTF-8 (no lone surrogates) that equals ``len(text)``.
    """
    return len(text)


def _mismatch(field: str, expected: object, actual: object) -> list[str]:
    if expected == actual:
        return []
    return [f"{field}: expected {expected!r}, got {actual!r}"]


def check_served_by(api: str, served_by: str) -> list[str]:
    """Check that a response says it was served by the API it was sent to."""
    return _mismatch("served_by", api, served_by)


def check_echo(
    *,
    message: str,
    repeat: int,
    echoed_message: str,
    repeated: int,
    served_by: str,
) -> list[str]:
    """Check an ``echo-alpha`` echo response against its request."""
    return [
        *_mismatch("message", expected_echo_message(message, repeat), echoed_message),
        *_mismatch("repeated", repeat, repeated),
        *check_served_by(ECHO_ALPHA, served_by),
    ]


def check_reverse(  # noqa: PLR0913 - one keyword per response field keeps call sites explicit
    *,
    text: str,
    tags: Sequence[str],
    uppercase: bool,
    reversed_text: str,
    echoed_tags: Sequence[str],
    char_count: int,
    served_by: str,
) -> list[str]:
    """Check an ``echo-beta`` reverse response against its request."""
    return [
        *_mismatch("reversed", expected_reversed(text, uppercase=uppercase), reversed_text),
        *_mismatch("tags", list(tags), list(echoed_tags)),
        *_mismatch("char_count", expected_char_count(text), char_count),
        *check_served_by(ECHO_BETA, served_by),
    ]
