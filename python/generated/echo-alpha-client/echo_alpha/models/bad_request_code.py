from enum import StrEnum


class BadRequestCode(StrEnum):
    BADREQUEST = "BadRequest"

    def __str__(self) -> str:
        return str(self.value)
