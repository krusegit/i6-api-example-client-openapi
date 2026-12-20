from enum import StrEnum


class GatewayTimeoutCode(StrEnum):
    GATEWAYTIMEOUT = "GatewayTimeout"

    def __str__(self) -> str:
        return str(self.value)
