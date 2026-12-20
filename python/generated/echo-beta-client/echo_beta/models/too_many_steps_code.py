from enum import StrEnum


class TooManyStepsCode(StrEnum):
    TOOMANYSTEPS = "TooManySteps"

    def __str__(self) -> str:
        return str(self.value)
