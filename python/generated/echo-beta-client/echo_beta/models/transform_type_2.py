from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.replace import Replace


T = TypeVar("T", bound="TransformType2")


@_attrs_define
class TransformType2:
    """
    Attributes:
        replace (Replace): Replace every (non-overlapping, left to right) occurrence of `from` by `to`.
    """

    replace: Replace

    def to_dict(self) -> dict[str, Any]:
        replace = self.replace.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "replace": replace,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.replace import Replace  # noqa: PLC0415

        d = dict(src_dict)
        replace = Replace.from_dict(d.pop("replace"))

        transform_type_2 = cls(
            replace=replace,
        )

        return transform_type_2
