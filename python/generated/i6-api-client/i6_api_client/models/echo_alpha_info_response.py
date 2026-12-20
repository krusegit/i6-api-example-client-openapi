from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="EchoAlphaInfoResponse")


@_attrs_define
class EchoAlphaInfoResponse:
    """Identity and uptime of the serving instance.

    Attributes:
        name (str): API name.
        version (str): API version.
        instance (str): Instance id of the serving process.
        uptime_ms (int): Milliseconds since the instance started.
    """

    name: str
    version: str
    instance: str
    uptime_ms: int

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        version = self.version

        instance = self.instance

        uptime_ms = self.uptime_ms

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "version": version,
                "instance": instance,
                "uptime_ms": uptime_ms,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        version = d.pop("version")

        instance = d.pop("instance")

        uptime_ms = d.pop("uptime_ms")

        echo_alpha_info_response = cls(
            name=name,
            version=version,
            instance=instance,
            uptime_ms=uptime_ms,
        )

        return echo_alpha_info_response
