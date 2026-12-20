from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.applied_step import AppliedStep
    from ..models.transform_response_stats import TransformResponseStats


T = TypeVar("T", bound="TransformResponse")


@_attrs_define
class TransformResponse:
    """The transformed text, every intermediate result and statistics.

    Attributes:
        result (str): The text after the last step (the input if there are no steps).
        applied (list[AppliedStep]): Every step with its output, in order.
        stats (TransformResponseStats): `chars_in` (input characters), `chars_out` (result characters) and
            `steps` (steps applied).
        served_by (str): Name of the API that served the request.
        instance (str): Instance id of the serving process.
    """

    result: str
    applied: list[AppliedStep]
    stats: TransformResponseStats
    served_by: str
    instance: str

    def to_dict(self) -> dict[str, Any]:
        result = self.result

        applied = []
        for applied_item_data in self.applied:
            applied_item = applied_item_data.to_dict()
            applied.append(applied_item)

        stats = self.stats.to_dict()

        served_by = self.served_by

        instance = self.instance

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "result": result,
                "applied": applied,
                "stats": stats,
                "served_by": served_by,
                "instance": instance,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.applied_step import AppliedStep  # noqa: PLC0415
        from ..models.transform_response_stats import TransformResponseStats  # noqa: PLC0415

        d = dict(src_dict)
        result = d.pop("result")

        applied = []
        _applied = d.pop("applied")
        for applied_item_data in _applied:
            applied_item = AppliedStep.from_dict(applied_item_data)

            applied.append(applied_item)

        stats = TransformResponseStats.from_dict(d.pop("stats"))

        served_by = d.pop("served_by")

        instance = d.pop("instance")

        transform_response = cls(
            result=result,
            applied=applied,
            stats=stats,
            served_by=served_by,
            instance=instance,
        )

        return transform_response
