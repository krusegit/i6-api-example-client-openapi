from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.forbidden_word_code import ForbiddenWordCode

T = TypeVar("T", bound="ForbiddenWord")


@_attrs_define
class ForbiddenWord:
    """The message contains a forbidden word (`forbidden`, `secret` or
    `classified`, compared case-insensitively on words split at
    non-alphanumeric characters).

        Attributes:
            code (ForbiddenWordCode):
            message (str): Human-readable message.
            word (str): The forbidden word found (lowercase list entry).
    """

    code: ForbiddenWordCode
    message: str
    word: str

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        message = self.message

        word = self.word

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "message": message,
                "word": word,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = ForbiddenWordCode(d.pop("code"))

        message = d.pop("message")

        word = d.pop("word")

        forbidden_word = cls(
            code=code,
            message=message,
            word=word,
        )

        return forbidden_word
