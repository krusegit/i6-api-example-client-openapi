from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.method_not_allowed_code import MethodNotAllowedCode

T = TypeVar("T", bound="MethodNotAllowed")


@_attrs_define
class MethodNotAllowed:
    """The path exists, but not for this method.

    Attributes:
        code (MethodNotAllowedCode):
        message (str): Human-readable message.
    """

    code: MethodNotAllowedCode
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
        code = MethodNotAllowedCode(d.pop("code"))

        message = d.pop("message")

        method_not_allowed = cls(
            code=code,
            message=message,
        )

        return method_not_allowed
