from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.quota_exceeded_code import QuotaExceededCode

T = TypeVar("T", bound="QuotaExceeded")


@_attrs_define
class QuotaExceeded:
    """The echo quota is exhausted: sent when the message is exactly
    `trigger:quota` (a deterministic demo trigger). Retry after `retry_after_ms`.

        Attributes:
            code (QuotaExceededCode):
            message (str): Human-readable message.
            retry_after_ms (int): Milliseconds to wait before retrying (1000); also sent as the
                `Retry-After` header, in whole seconds rounded up.
    """

    code: QuotaExceededCode
    message: str
    retry_after_ms: int

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        message = self.message

        retry_after_ms = self.retry_after_ms

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "message": message,
                "retry_after_ms": retry_after_ms,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = QuotaExceededCode(d.pop("code"))

        message = d.pop("message")

        retry_after_ms = d.pop("retry_after_ms")

        quota_exceeded = cls(
            code=code,
            message=message,
            retry_after_ms=retry_after_ms,
        )

        return quota_exceeded
