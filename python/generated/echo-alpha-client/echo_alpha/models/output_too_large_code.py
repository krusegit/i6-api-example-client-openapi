from enum import StrEnum


class OutputTooLargeCode(StrEnum):
    OUTPUTTOOLARGE = "OutputTooLarge"

    def __str__(self) -> str:
        return str(self.value)
