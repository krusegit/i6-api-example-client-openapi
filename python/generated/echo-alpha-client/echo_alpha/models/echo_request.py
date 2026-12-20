from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.echo_style import EchoStyle
from ..types import UNSET, Unset

T = TypeVar("T", bound="EchoRequest")


@_attrs_define
class EchoRequest:
    """Message to echo back.

    Attributes:
        message (str): Text to echo, at most 10000 characters. Exactly `trigger:quota` fails with
            `QuotaExceeded`; the words `forbidden`, `secret` and `classified` (any
            case) fail with `ForbiddenWord`.
        repeat (int | Unset): How many times to repeat the message. The output must not exceed 100000
            characters (otherwise a `ValidationError` at `repeat`). Default: 1.
        style (EchoStyle | Unset): How the message is transformed before it is repeated. Default: EchoStyle.PLAIN.
    """

    message: str
    repeat: int | Unset = 1
    style: EchoStyle | Unset = EchoStyle.PLAIN

    def to_dict(self) -> dict[str, Any]:
        message = self.message

        repeat = self.repeat

        style: str | Unset = UNSET
        if not isinstance(self.style, Unset):
            style = self.style.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "message": message,
            }
        )
        if repeat is not UNSET:
            field_dict["repeat"] = repeat
        if style is not UNSET:
            field_dict["style"] = style

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        message = d.pop("message")

        repeat = d.pop("repeat", UNSET)

        _style = d.pop("style", UNSET)
        style: EchoStyle | Unset
        if isinstance(_style, Unset):
            style = UNSET
        else:
            style = EchoStyle(_style)

        echo_request = cls(
            message=message,
            repeat=repeat,
            style=style,
        )

        return echo_request
