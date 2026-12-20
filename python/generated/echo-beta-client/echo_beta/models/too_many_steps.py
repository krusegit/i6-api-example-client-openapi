from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.too_many_steps_code import TooManyStepsCode

T = TypeVar("T", bound="TooManySteps")


@_attrs_define
class TooManySteps:
    """The pipeline has more than 16 steps.

    Attributes:
        code (TooManyStepsCode):
        message (str): Human-readable message.
        max_ (int): The most steps allowed (16).
    """

    code: TooManyStepsCode
    message: str
    max_: int

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        message = self.message

        max_ = self.max_

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "message": message,
                "max": max_,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = TooManyStepsCode(d.pop("code"))

        message = d.pop("message")

        max_ = d.pop("max")

        too_many_steps = cls(
            code=code,
            message=message,
            max_=max_,
        )

        return too_many_steps
