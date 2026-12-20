from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="EchoAlphaEchoRequest")


@_attrs_define
class EchoAlphaEchoRequest:
    """Message to echo back.

    Attributes:
        message (str): Text to echo.
        repeat (int | Unset): How many times to repeat the message (default 1).
    """

    message: str
    repeat: int | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        message = self.message

        repeat = self.repeat

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "message": message,
            }
        )
        if repeat is not UNSET:
            field_dict["repeat"] = repeat

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        message = d.pop("message")

        repeat = d.pop("repeat", UNSET)

        echo_alpha_echo_request = cls(
            message=message,
            repeat=repeat,
        )

        return echo_alpha_echo_request
