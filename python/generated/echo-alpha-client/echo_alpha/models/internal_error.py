from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.internal_error_code import InternalErrorCode

T = TypeVar("T", bound="InternalError")


@_attrs_define
class InternalError:
    """Unexpected failure in the API.

    Attributes:
        code (InternalErrorCode):
        message (str): Human-readable message.
    """

    code: InternalErrorCode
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
        code = InternalErrorCode(d.pop("code"))

        message = d.pop("message")

        internal_error = cls(
            code=code,
            message=message,
        )

        return internal_error
