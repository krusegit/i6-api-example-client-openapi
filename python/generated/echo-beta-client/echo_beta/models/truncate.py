from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="Truncate")


@_attrs_define
class Truncate:
    """Keep the first `max_chars` characters (Unicode scalar values).

    Attributes:
        max_chars (int): Characters to keep.
    """

    max_chars: int

    def to_dict(self) -> dict[str, Any]:
        max_chars = self.max_chars

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "max_chars": max_chars,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        max_chars = d.pop("max_chars")

        truncate = cls(
            max_chars=max_chars,
        )

        return truncate
