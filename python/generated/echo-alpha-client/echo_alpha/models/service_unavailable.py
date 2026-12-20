from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.service_unavailable_code import ServiceUnavailableCode

T = TypeVar("T", bound="ServiceUnavailable")


@_attrs_define
class ServiceUnavailable:
    """No healthy instance of the API, or the proxy is overloaded; retry later.

    Attributes:
        code (ServiceUnavailableCode):
        message (str): Human-readable message.
    """

    code: ServiceUnavailableCode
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
        code = ServiceUnavailableCode(d.pop("code"))

        message = d.pop("message")

        service_unavailable = cls(
            code=code,
            message=message,
        )

        return service_unavailable
