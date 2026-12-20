from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.echo_style import EchoStyle

T = TypeVar("T", bound="EchoResponse")


@_attrs_define
class EchoResponse:
    """Echoed message.

    Attributes:
        message (str): The styled message repeated `repeated` times.
        repeated (int): Number of repetitions applied.
        style (EchoStyle): How the message is transformed before it is repeated.
        served_by (str): Name of the API that served the request.
        instance (str): Instance id of the serving process.
    """

    message: str
    repeated: int
    style: EchoStyle
    served_by: str
    instance: str

    def to_dict(self) -> dict[str, Any]:
        message = self.message

        repeated = self.repeated

        style = self.style.value

        served_by = self.served_by

        instance = self.instance

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "message": message,
                "repeated": repeated,
                "style": style,
                "served_by": served_by,
                "instance": instance,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        message = d.pop("message")

        repeated = d.pop("repeated")

        style = EchoStyle(d.pop("style"))

        served_by = d.pop("served_by")

        instance = d.pop("instance")

        echo_response = cls(
            message=message,
            repeated=repeated,
            style=style,
            served_by=served_by,
            instance=instance,
        )

        return echo_response
