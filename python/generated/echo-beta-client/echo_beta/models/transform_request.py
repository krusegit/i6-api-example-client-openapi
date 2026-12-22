from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.case_step import CaseStep
    from ..models.replace_step import ReplaceStep
    from ..models.reverse_step import ReverseStep
    from ..models.truncate_step import TruncateStep


T = TypeVar("T", bound="TransformRequest")


@_attrs_define
class TransformRequest:
    """A text and the pipeline of steps to apply to it, in order.

    Attributes:
        text (str): Input text, at most 10000 characters.
        steps (list[CaseStep | ReplaceStep | ReverseStep | TruncateStep]): Steps applied in order, at most 16.
    """

    text: str
    steps: list[CaseStep | ReplaceStep | ReverseStep | TruncateStep]

    def to_dict(self) -> dict[str, Any]:
        from ..models.case_step import CaseStep  # noqa: PLC0415
        from ..models.replace_step import ReplaceStep  # noqa: PLC0415
        from ..models.reverse_step import ReverseStep  # noqa: PLC0415

        text = self.text

        steps = []
        for steps_item_data in self.steps:
            steps_item: dict[str, Any]
            if isinstance(steps_item_data, ReverseStep):
                steps_item = steps_item_data.to_dict()
            elif isinstance(steps_item_data, CaseStep):
                steps_item = steps_item_data.to_dict()
            elif isinstance(steps_item_data, ReplaceStep):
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
        from ..models.case_step import CaseStep  # noqa: PLC0415
        from ..models.replace_step import ReplaceStep  # noqa: PLC0415
        from ..models.reverse_step import ReverseStep  # noqa: PLC0415
        from ..models.truncate_step import TruncateStep  # noqa: PLC0415

        d = dict(src_dict)
        text = d.pop("text")

        steps = []
        _steps = d.pop("steps")
        for steps_item_data in _steps:

            def _parse_steps_item(data: object) -> CaseStep | ReplaceStep | ReverseStep | TruncateStep:
                try:
                    if not isinstance(data, dict):
                        raise TypeError()
                    componentsschemas_transform_type_0 = ReverseStep.from_dict(data)

                    return componentsschemas_transform_type_0
                except (TypeError, ValueError, AttributeError, KeyError):
                    pass
                try:
                    if not isinstance(data, dict):
                        raise TypeError()
                    componentsschemas_transform_type_1 = CaseStep.from_dict(data)

                    return componentsschemas_transform_type_1
                except (TypeError, ValueError, AttributeError, KeyError):
                    pass
                try:
                    if not isinstance(data, dict):
                        raise TypeError()
                    componentsschemas_transform_type_2 = ReplaceStep.from_dict(data)

                    return componentsschemas_transform_type_2
                except (TypeError, ValueError, AttributeError, KeyError):
                    pass
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemas_transform_type_3 = TruncateStep.from_dict(data)

                return componentsschemas_transform_type_3

            steps_item = _parse_steps_item(steps_item_data)

            steps.append(steps_item)

        transform_request = cls(
            text=text,
            steps=steps,
        )

        return transform_request
