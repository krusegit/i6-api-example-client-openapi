from enum import StrEnum


class CaseStyle(StrEnum):
    LOWER = "lower"
    TITLE = "title"
    UPPER = "upper"

    def __str__(self) -> str:
        return str(self.value)
