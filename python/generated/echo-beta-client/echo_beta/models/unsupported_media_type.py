from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.unsupported_media_type_code import UnsupportedMediaTypeCode

T = TypeVar("T", bound="UnsupportedMediaType")


@_attrs_define
class UnsupportedMediaType:
    """The request body is not `application/json`.

    Attributes:
        code (UnsupportedMediaTypeCode):
        message (str): Human-readable message.
    """

    code: UnsupportedMediaTypeCode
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
        code = UnsupportedMediaTypeCode(d.pop("code"))

        message = d.pop("message")

        unsupported_media_type = cls(
            code=code,
            message=message,
        )

        return unsupported_media_type
