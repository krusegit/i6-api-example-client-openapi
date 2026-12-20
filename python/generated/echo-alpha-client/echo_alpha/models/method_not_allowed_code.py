from enum import StrEnum


class MethodNotAllowedCode(StrEnum):
    METHODNOTALLOWED = "MethodNotAllowed"

    def __str__(self) -> str:
        return str(self.value)
