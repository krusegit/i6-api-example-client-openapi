from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.empty_pattern_code import EmptyPatternCode

T = TypeVar("T", bound="EmptyPattern")


@_attrs_define
class EmptyPattern:
    """A `replace` step has an empty `from` pattern.

    Attributes:
        code (EmptyPatternCode):
        message (str): Human-readable message.
        step_index (int): Index of the offending step.
    """

    code: EmptyPatternCode
    message: str
    step_index: int

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        message = self.message

        step_index = self.step_index

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "message": message,
                "step_index": step_index,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = EmptyPatternCode(d.pop("code"))

        message = d.pop("message")

        step_index = d.pop("step_index")

        empty_pattern = cls(
            code=code,
            message=message,
            step_index=step_index,
        )

        return empty_pattern
