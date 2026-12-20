from enum import StrEnum


class InternalErrorCode(StrEnum):
    INTERNALERROR = "InternalError"

    def __str__(self) -> str:
        return str(self.value)
