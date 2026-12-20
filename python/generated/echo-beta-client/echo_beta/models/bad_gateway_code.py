from enum import StrEnum


class BadGatewayCode(StrEnum):
    BADGATEWAY = "BadGateway"

    def __str__(self) -> str:
        return str(self.value)
