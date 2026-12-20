from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.gateway_timeout_code import GatewayTimeoutCode

T = TypeVar("T", bound="GatewayTimeout")


@_attrs_define
class GatewayTimeout:
    """The API did not answer in time.

    Attributes:
        code (GatewayTimeoutCode):
        message (str): Human-readable message.
    """

    code: GatewayTimeoutCode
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
        code = GatewayTimeoutCode(d.pop("code"))

        message = d.pop("message")

        gateway_timeout = cls(
            code=code,
            message=message,
        )

        return gateway_timeout
