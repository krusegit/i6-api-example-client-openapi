from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.step_kind import StepKind

if TYPE_CHECKING:
    from ..models.case_step import CaseStep
    from ..models.replace_step import ReplaceStep
    from ..models.reverse_step import ReverseStep
    from ..models.truncate_step import TruncateStep


T = TypeVar("T", bound="AppliedStep")


@_attrs_define
class AppliedStep:
    """One applied step and its output.

    Attributes:
        step_index (int): Index of the step in `steps` (from 0).
        kind (StepKind): The kind of a step.
        step (CaseStep | ReplaceStep | ReverseStep | TruncateStep): One step: an object with exactly one key naming the
            step.
        output (str): The text after this step.
    """

    step_index: int
    kind: StepKind
    step: CaseStep | ReplaceStep | ReverseStep | TruncateStep
    output: str

    def to_dict(self) -> dict[str, Any]:
        from ..models.case_step import CaseStep  # noqa: PLC0415
        from ..models.replace_step import ReplaceStep  # noqa: PLC0415
        from ..models.reverse_step import ReverseStep  # noqa: PLC0415

        step_index = self.step_index

        kind = self.kind.value

        step: dict[str, Any]
        if isinstance(self.step, ReverseStep):
            step = self.step.to_dict()
        elif isinstance(self.step, CaseStep):
            step = self.step.to_dict()
        elif isinstance(self.step, ReplaceStep):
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
        from ..models.case_step import CaseStep  # noqa: PLC0415
        from ..models.replace_step import ReplaceStep  # noqa: PLC0415
        from ..models.reverse_step import ReverseStep  # noqa: PLC0415
        from ..models.truncate_step import TruncateStep  # noqa: PLC0415

        d = dict(src_dict)
        step_index = d.pop("step_index")

        kind = StepKind(d.pop("kind"))

        def _parse_step(data: object) -> CaseStep | ReplaceStep | ReverseStep | TruncateStep:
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

        step = _parse_step(d.pop("step"))

        output = d.pop("output")

        applied_step = cls(
            step_index=step_index,
            kind=kind,
            step=step,
            output=output,
        )

        return applied_step
