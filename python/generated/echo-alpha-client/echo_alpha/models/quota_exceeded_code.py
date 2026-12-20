from enum import StrEnum


class QuotaExceededCode(StrEnum):
    QUOTAEXCEEDED = "QuotaExceeded"

    def __str__(self) -> str:
        return str(self.value)
