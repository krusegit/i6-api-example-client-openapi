from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.bad_gateway_code import BadGatewayCode

T = TypeVar("T", bound="BadGateway")


@_attrs_define
class BadGateway:
    """The proxy could not reach the API or got an invalid response from it.

    Attributes:
        code (BadGatewayCode):
        message (str): Human-readable message.
    """

    code: BadGatewayCode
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
        code = BadGatewayCode(d.pop("code"))

        message = d.pop("message")

        bad_gateway = cls(
            code=code,
            message=message,
        )

        return bad_gateway
