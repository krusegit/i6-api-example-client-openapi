from enum import StrEnum


class NotFoundCode(StrEnum):
    NOTFOUND = "NotFound"

    def __str__(self) -> str:
        return str(self.value)
