from __future__ import annotations

import pytest

from i6_example.verify import (
    check_echo,
    check_reverse,
    check_served_by,
    expected_char_count,
    expected_echo_message,
    expected_reversed,
)

NON_ASCII = "héllo 👋"


def test_echo_message_concatenates_without_separator() -> None:
    assert expected_echo_message("ab", 3) == "ababab"
    assert expected_echo_message(NON_ASCII, 2) == "héllo 👋héllo 👋"
    assert expected_echo_message("x", 1) == "x"


def test_reverse_by_code_points() -> None:
    assert expected_reversed(NON_ASCII, uppercase=False) == "👋 olléh"
    assert expected_reversed(NON_ASCII, uppercase=True) == "👋 OLLÉH"


def test_reverse_splits_combining_sequences() -> None:
    # "e" + COMBINING ACUTE ACCENT is two code points; reversal moves the accent first.
    assert expected_reversed("e\u0301x", uppercase=False) == "x\u0301e"


def test_reverse_happens_before_uppercase() -> None:
    # U+FB01 LATIN SMALL LIGATURE FI uppercases to two letters.
    assert expected_reversed("\ufb01x", uppercase=True) == "XFI"
    assert expected_reversed("ß", uppercase=True) == "SS"


@pytest.mark.parametrize(
    ("text", "count"),
    [("", 0), ("abc", 3), (NON_ASCII, 7), ("e\u0301", 2), ("👨‍👩‍👧", 5)],
)
def test_char_count_is_code_points(text: str, count: int) -> None:
    assert expected_char_count(text) == count


def test_check_served_by() -> None:
    assert check_served_by("echo-alpha", "echo-alpha") == []
    assert check_served_by("echo-alpha", "echo-beta") == [
        "served_by: expected 'echo-alpha', got 'echo-beta'"
    ]


def test_check_echo_accepts_correct_response() -> None:
    problems = check_echo(
        message=NON_ASCII,
        repeat=3,
        echoed_message=NON_ASCII * 3,
        repeated=3,
        served_by="echo-alpha",
    )
    assert problems == []


def test_check_echo_reports_every_mismatch() -> None:
    problems = check_echo(
        message="hi",
        repeat=3,
        echoed_message="hihi",
        repeated=2,
        served_by="echo-beta",
    )
    assert problems == [
        "message: expected 'hihihi', got 'hihi'",
        "repeated: expected 3, got 2",
        "served_by: expected 'echo-alpha', got 'echo-beta'",
    ]


def test_check_reverse_accepts_correct_response() -> None:
    problems = check_reverse(
        text=NON_ASCII,
        tags=["a", "ü"],
        uppercase=True,
        reversed_text="👋 OLLÉH",
        echoed_tags=["a", "ü"],
        char_count=7,
        served_by="echo-beta",
    )
    assert problems == []


def test_check_reverse_rejects_utf8_byte_count_and_wrong_tags() -> None:
    problems = check_reverse(
        text=NON_ASCII,
        tags=["a"],
        uppercase=False,
        reversed_text="👋 olléh",
        echoed_tags=[],
        char_count=len(NON_ASCII.encode()),
        served_by="echo-beta",
    )
    assert problems == ["tags: expected ['a'], got []", "char_count: expected 7, got 11"]
