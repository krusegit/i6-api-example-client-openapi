from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.output_too_large_code import OutputTooLargeCode

T = TypeVar("T", bound="OutputTooLarge")


@_attrs_define
class OutputTooLarge:
    """The output would be longer than 100000 characters.

    Attributes:
        code (OutputTooLargeCode):
        message (str): Human-readable message.
        max_chars (int): The output limit in characters (100000).
        requested_chars (int): Characters the output would have: styled message characters times `repeat`.
    """

    code: OutputTooLargeCode
    message: str
    max_chars: int
    requested_chars: int

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        message = self.message

        max_chars = self.max_chars

        requested_chars = self.requested_chars

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "message": message,
                "max_chars": max_chars,
                "requested_chars": requested_chars,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = OutputTooLargeCode(d.pop("code"))

        message = d.pop("message")

        max_chars = d.pop("max_chars")

        requested_chars = d.pop("requested_chars")

        output_too_large = cls(
            code=code,
            message=message,
            max_chars=max_chars,
            requested_chars=requested_chars,
        )

        return output_too_large
