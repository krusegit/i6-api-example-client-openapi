from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.payload_too_large_code import PayloadTooLargeCode

T = TypeVar("T", bound="PayloadTooLarge")


@_attrs_define
class PayloadTooLarge:
    """The request body exceeds the size limit.

    Attributes:
        code (PayloadTooLargeCode):
        message (str): Human-readable message.
    """

    code: PayloadTooLargeCode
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
        code = PayloadTooLargeCode(d.pop("code"))

        message = d.pop("message")

        payload_too_large = cls(
            code=code,
            message=message,
        )

        return payload_too_large
