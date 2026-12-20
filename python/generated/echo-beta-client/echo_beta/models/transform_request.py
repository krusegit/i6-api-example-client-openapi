from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.transform_type_0 import TransformType0
    from ..models.transform_type_1 import TransformType1
    from ..models.transform_type_2 import TransformType2
    from ..models.transform_type_3 import TransformType3


T = TypeVar("T", bound="TransformRequest")


@_attrs_define
class TransformRequest:
    """A text and the pipeline of steps to apply to it, in order.

    Attributes:
        text (str): Input text, at most 10000 characters.
        steps (list[TransformType0 | TransformType1 | TransformType2 | TransformType3]): Steps applied in order. More
            than 16 fail with `TooManySteps`
            (more than 64 are rejected as invalid).
    """

    text: str
    steps: list[TransformType0 | TransformType1 | TransformType2 | TransformType3]

    def to_dict(self) -> dict[str, Any]:
        from ..models.transform_type_0 import TransformType0  # noqa: PLC0415
        from ..models.transform_type_1 import TransformType1  # noqa: PLC0415
        from ..models.transform_type_2 import TransformType2  # noqa: PLC0415

        text = self.text

        steps = []
        for steps_item_data in self.steps:
            steps_item: dict[str, Any]
            if isinstance(steps_item_data, TransformType0):
                steps_item = steps_item_data.to_dict()
            elif isinstance(steps_item_data, TransformType1):
                steps_item = steps_item_data.to_dict()
            elif isinstance(steps_item_data, TransformType2):
                steps_item = steps_item_data.to_dict()
            else:
                steps_item = steps_item_data.to_dict()

            steps.append(steps_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "text": text,
                "steps": steps,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.transform_type_0 import TransformType0  # noqa: PLC0415
        from ..models.transform_type_1 import TransformType1  # noqa: PLC0415
        from ..models.transform_type_2 import TransformType2  # noqa: PLC0415
        from ..models.transform_type_3 import TransformType3  # noqa: PLC0415

        d = dict(src_dict)
        text = d.pop("text")

        steps = []
        _steps = d.pop("steps")
        for steps_item_data in _steps:

            def _parse_steps_item(data: object) -> TransformType0 | TransformType1 | TransformType2 | TransformType3:
                try:
                    if not isinstance(data, dict):
                        raise TypeError()
                    componentsschemas_transform_type_0 = TransformType0.from_dict(data)

                    return componentsschemas_transform_type_0
                except (TypeError, ValueError, AttributeError, KeyError):
                    pass
                try:
                    if not isinstance(data, dict):
                        raise TypeError()
                    componentsschemas_transform_type_1 = TransformType1.from_dict(data)

                    return componentsschemas_transform_type_1
                except (TypeError, ValueError, AttributeError, KeyError):
                    pass
                try:
                    if not isinstance(data, dict):
                        raise TypeError()
                    componentsschemas_transform_type_2 = TransformType2.from_dict(data)

                    return componentsschemas_transform_type_2
                except (TypeError, ValueError, AttributeError, KeyError):
                    pass
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemas_transform_type_3 = TransformType3.from_dict(data)

                return componentsschemas_transform_type_3

            steps_item = _parse_steps_item(steps_item_data)

            steps.append(steps_item)

        transform_request = cls(
            text=text,
            steps=steps,
        )

        return transform_request
