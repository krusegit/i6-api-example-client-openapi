from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.case import Case


T = TypeVar("T", bound="CaseStep")


@_attrs_define
class CaseStep:
    """
    Attributes:
        case (Case): Change the letter case of the text.
    """

    case: Case

    def to_dict(self) -> dict[str, Any]:
        case = self.case.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "case": case,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.case import Case  # noqa: PLC0415

        d = dict(src_dict)
        case = Case.from_dict(d.pop("case"))

        case_step = cls(
            case=case,
        )

        return case_step
