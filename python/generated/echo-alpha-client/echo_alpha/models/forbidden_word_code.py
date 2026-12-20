from enum import StrEnum


class ForbiddenWordCode(StrEnum):
    FORBIDDENWORD = "ForbiddenWord"

    def __str__(self) -> str:
        return str(self.value)
