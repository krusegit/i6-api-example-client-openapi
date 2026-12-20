from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.result_too_large_code import ResultTooLargeCode

T = TypeVar("T", bound="ResultTooLarge")


@_attrs_define
class ResultTooLarge:
    """A step's result is longer than 10000 characters (replacements could
    otherwise grow the text exponentially).

        Attributes:
            code (ResultTooLargeCode):
            message (str): Human-readable message.
            step_index (int): Index of the step whose result is too large.
            max_chars (int): The limit in characters (10000).
    """

    code: ResultTooLargeCode
    message: str
    step_index: int
    max_chars: int

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        message = self.message

        step_index = self.step_index

        max_chars = self.max_chars

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "message": message,
                "step_index": step_index,
                "max_chars": max_chars,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = ResultTooLargeCode(d.pop("code"))

        message = d.pop("message")

        step_index = d.pop("step_index")

        max_chars = d.pop("max_chars")

        result_too_large = cls(
            code=code,
            message=message,
            step_index=step_index,
            max_chars=max_chars,
        )

        return result_too_large
