from enum import StrEnum


class EmptyPatternCode(StrEnum):
    EMPTYPATTERN = "EmptyPattern"

    def __str__(self) -> str:
        return str(self.value)
