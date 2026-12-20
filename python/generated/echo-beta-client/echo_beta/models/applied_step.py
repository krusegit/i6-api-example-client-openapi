from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.step_kind import StepKind

if TYPE_CHECKING:
    from ..models.transform_type_0 import TransformType0
    from ..models.transform_type_1 import TransformType1
    from ..models.transform_type_2 import TransformType2
    from ..models.transform_type_3 import TransformType3


T = TypeVar("T", bound="AppliedStep")


@_attrs_define
class AppliedStep:
    """One applied step and its output.

    Attributes:
        step_index (int): Index of the step in `steps` (from 0).
        kind (StepKind): The kind of a step.
        step (TransformType0 | TransformType1 | TransformType2 | TransformType3): One step: an object with exactly one
            key naming the step.
        output (str): The text after this step.
    """

    step_index: int
    kind: StepKind
    step: TransformType0 | TransformType1 | TransformType2 | TransformType3
    output: str

    def to_dict(self) -> dict[str, Any]:
        from ..models.transform_type_0 import TransformType0  # noqa: PLC0415
        from ..models.transform_type_1 import TransformType1  # noqa: PLC0415
        from ..models.transform_type_2 import TransformType2  # noqa: PLC0415

        step_index = self.step_index

        kind = self.kind.value

        step: dict[str, Any]
        if isinstance(self.step, TransformType0):
            step = self.step.to_dict()
        elif isinstance(self.step, TransformType1):
            step = self.step.to_dict()
        elif isinstance(self.step, TransformType2):
            step = self.step.to_dict()
        else:
            step = self.step.to_dict()

        output = self.output

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "step_index": step_index,
                "kind": kind,
                "step": step,
                "output": output,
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
        step_index = d.pop("step_index")

        kind = StepKind(d.pop("kind"))

        def _parse_step(data: object) -> TransformType0 | TransformType1 | TransformType2 | TransformType3:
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

        step = _parse_step(d.pop("step"))

        output = d.pop("output")

        applied_step = cls(
            step_index=step_index,
            kind=kind,
            step=step,
            output=output,
        )

        return applied_step
