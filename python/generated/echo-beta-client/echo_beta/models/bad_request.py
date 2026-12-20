from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.bad_request_code import BadRequestCode

T = TypeVar("T", bound="BadRequest")


@_attrs_define
class BadRequest:
    """The request is malformed: the body is not valid JSON, or the target is invalid.

    Attributes:
        code (BadRequestCode):
        message (str): Human-readable message.
    """

    code: BadRequestCode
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
        code = BadRequestCode(d.pop("code"))

        message = d.pop("message")

        bad_request = cls(
            code=code,
            message=message,
        )

        return bad_request
