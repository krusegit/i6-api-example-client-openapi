from enum import StrEnum


class ValidationErrorCode(StrEnum):
    VALIDATIONERROR = "ValidationError"

    def __str__(self) -> str:
        return str(self.value)
