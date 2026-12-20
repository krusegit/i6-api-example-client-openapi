from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.not_found_code import NotFoundCode

T = TypeVar("T", bound="NotFound")


@_attrs_define
class NotFound:
    """The addressed API, route or operation does not exist.

    Attributes:
        code (NotFoundCode):
        message (str): Human-readable message.
    """

    code: NotFoundCode
    message: str

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        message = self.message

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "message": message,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = NotFoundCode(d.pop("code"))

        message = d.pop("message")

        not_found = cls(
            code=code,
            message=message,
        )

        return not_found
