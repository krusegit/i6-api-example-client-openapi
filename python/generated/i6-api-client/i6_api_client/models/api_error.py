from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.api_error_body import ApiErrorBody


T = TypeVar("T", bound="ApiError")


@_attrs_define
class ApiError:
    """Error envelope sent with every non-200 response.

    Attributes:
        error (ApiErrorBody): The error inside the envelope.
    """

    error: ApiErrorBody

    def to_dict(self) -> dict[str, Any]:
        error = self.error.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "error": error,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.api_error_body import ApiErrorBody  # noqa: PLC0415

        d = dict(src_dict)
        error = ApiErrorBody.from_dict(d.pop("error"))

        api_error = cls(
            error=error,
        )

        return api_error
