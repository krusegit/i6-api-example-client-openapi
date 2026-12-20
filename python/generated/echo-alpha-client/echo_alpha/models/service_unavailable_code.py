from enum import StrEnum


class ServiceUnavailableCode(StrEnum):
    SERVICEUNAVAILABLE = "ServiceUnavailable"

    def __str__(self) -> str:
        return str(self.value)
