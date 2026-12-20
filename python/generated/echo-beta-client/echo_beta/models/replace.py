from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="Replace")


@_attrs_define
class Replace:
    """Replace every (non-overlapping, left to right) occurrence of `from` by `to`.

    Attributes:
        from_ (str): The pattern, 1 to 64 characters (empty fails with `EmptyPattern`).
        to (str): The replacement, at most 64 characters.
    """

    from_: str
    to: str

    def to_dict(self) -> dict[str, Any]:
        from_ = self.from_

        to = self.to

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "from": from_,
                "to": to,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        from_ = d.pop("from")

        to = d.pop("to")

        replace = cls(
            from_=from_,
            to=to,
        )

        return replace
