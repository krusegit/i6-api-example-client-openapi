from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="EchoAlphaEchoResponse")


@_attrs_define
class EchoAlphaEchoResponse:
    """Echoed message.

    Attributes:
        message (str): The message repeated `repeated` times.
        repeated (int): Number of repetitions applied.
        served_by (str): Name of the API that served the request.
        instance (str): Instance id of the serving process.
    """

    message: str
    repeated: int
    served_by: str
    instance: str

    def to_dict(self) -> dict[str, Any]:
        message = self.message

        repeated = self.repeated

        served_by = self.served_by

        instance = self.instance

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "message": message,
                "repeated": repeated,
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

        served_by = d.pop("served_by")

        instance = d.pop("instance")

        echo_alpha_echo_response = cls(
            message=message,
            repeated=repeated,
            served_by=served_by,
            instance=instance,
        )

        return echo_alpha_echo_response
