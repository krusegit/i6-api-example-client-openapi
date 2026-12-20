from enum import StrEnum


class ResultTooLargeCode(StrEnum):
    RESULTTOOLARGE = "ResultTooLarge"

    def __str__(self) -> str:
        return str(self.value)
