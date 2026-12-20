from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.truncate import Truncate


T = TypeVar("T", bound="TransformType3")


@_attrs_define
class TransformType3:
    """
    Attributes:
        truncate (Truncate): Keep the first `max_chars` characters (Unicode scalar values).
    """

    truncate: Truncate

    def to_dict(self) -> dict[str, Any]:
        truncate = self.truncate.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "truncate": truncate,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.truncate import Truncate  # noqa: PLC0415

        d = dict(src_dict)
        truncate = Truncate.from_dict(d.pop("truncate"))

        transform_type_3 = cls(
            truncate=truncate,
        )

        return transform_type_3
