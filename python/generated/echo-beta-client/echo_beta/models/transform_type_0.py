from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.reverse import Reverse


T = TypeVar("T", bound="TransformType0")


@_attrs_define
class TransformType0:
    """
    Attributes:
        reverse (Reverse): Reverse the text by Unicode scalar value.
    """

    reverse: Reverse

    def to_dict(self) -> dict[str, Any]:
        reverse = self.reverse.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "reverse": reverse,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reverse import Reverse  # noqa: PLC0415

        d = dict(src_dict)
        reverse = Reverse.from_dict(d.pop("reverse"))

        transform_type_0 = cls(
            reverse=reverse,
        )

        return transform_type_0
