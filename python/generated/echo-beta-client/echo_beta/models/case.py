from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.case_style import CaseStyle

T = TypeVar("T", bound="Case")


@_attrs_define
class Case:
    """Change the letter case of the text.

    Attributes:
        style (CaseStyle): A letter case.
    """

    style: CaseStyle

    def to_dict(self) -> dict[str, Any]:
        style = self.style.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "style": style,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        style = CaseStyle(d.pop("style"))

        case = cls(
            style=style,
        )

        return case
