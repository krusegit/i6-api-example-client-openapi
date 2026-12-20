from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="EchoBetaReverseRequest")


@_attrs_define
class EchoBetaReverseRequest:
    """Text to reverse.

    Attributes:
        text (str): Text to reverse (by Unicode scalar value), at most 10000 characters.
        tags (list[str]): Tags echoed back unchanged: at most 100, each at most 256 characters.
        uppercase (bool | Unset): Uppercase the reversed text. Default: False.
    """

    text: str
    tags: list[str]
    uppercase: bool | Unset = False

    def to_dict(self) -> dict[str, Any]:
        text = self.text

        tags = self.tags

        uppercase = self.uppercase

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "text": text,
                "tags": tags,
            }
        )
        if uppercase is not UNSET:
            field_dict["uppercase"] = uppercase

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        text = d.pop("text")

        tags = cast(list[str], d.pop("tags"))

        uppercase = d.pop("uppercase", UNSET)

        echo_beta_reverse_request = cls(
            text=text,
            tags=tags,
            uppercase=uppercase,
        )

        return echo_beta_reverse_request
