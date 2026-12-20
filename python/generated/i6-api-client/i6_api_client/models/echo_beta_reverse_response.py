from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="EchoBetaReverseResponse")


@_attrs_define
class EchoBetaReverseResponse:
    """Reversed text.

    Attributes:
        reversed_ (str): The reversed (optionally uppercased) text.
        tags (list[str]): Tags from the request.
        char_count (int): Number of Unicode scalar values in `text`.
        served_by (str): Name of the API that served the request.
        instance (str): Instance id of the serving process.
    """

    reversed_: str
    tags: list[str]
    char_count: int
    served_by: str
    instance: str

    def to_dict(self) -> dict[str, Any]:
        reversed_ = self.reversed_

        tags = self.tags

        char_count = self.char_count

        served_by = self.served_by

        instance = self.instance

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "reversed": reversed_,
                "tags": tags,
                "char_count": char_count,
                "served_by": served_by,
                "instance": instance,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        reversed_ = d.pop("reversed")

        tags = cast(list[str], d.pop("tags"))

        char_count = d.pop("char_count")

        served_by = d.pop("served_by")

        instance = d.pop("instance")

        echo_beta_reverse_response = cls(
            reversed_=reversed_,
            tags=tags,
            char_count=char_count,
            served_by=served_by,
            instance=instance,
        )

        return echo_beta_reverse_response
