from enum import StrEnum


class StepKind(StrEnum):
    CASE = "case"
    REPLACE = "replace"
    REVERSE = "reverse"
    TRUNCATE = "truncate"

    def __str__(self) -> str:
        return str(self.value)
