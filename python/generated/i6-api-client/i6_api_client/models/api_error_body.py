from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ApiErrorBody")


@_attrs_define
class ApiErrorBody:
    """The error inside the envelope.

    Attributes:
        code (str): Machine-readable snake_case error code, e.g. `bad_request`.
        message (str): Human-readable error message.
    """

    code: str
    message: str

    def to_dict(self) -> dict[str, Any]:
        code = self.code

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
        code = d.pop("code")

        message = d.pop("message")

        api_error_body = cls(
            code=code,
            message=message,
        )

        return api_error_body
