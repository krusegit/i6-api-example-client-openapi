from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.validation_error_code import ValidationErrorCode

T = TypeVar("T", bound="ValidationError")


@_attrs_define
class ValidationError:
    """The request body is valid JSON but violates the operation's types or
    constraints: a wrong type, a missing or unknown field, an unknown enum
    value or union variant, or a violated field rule.

        Attributes:
            code (ValidationErrorCode):
            message (str): Human-readable message.
            field (str): Path of the offending value (`items[2].name`; empty for the whole body).
            reason (str): What is wrong with it.
    """

    code: ValidationErrorCode
    message: str
    field: str
    reason: str

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        message = self.message

        field = self.field

        reason = self.reason

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "message": message,
                "field": field,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = ValidationErrorCode(d.pop("code"))

        message = d.pop("message")

        field = d.pop("field")

        reason = d.pop("reason")

        validation_error = cls(
            code=code,
            message=message,
            field=field,
            reason=reason,
        )

        return validation_error
