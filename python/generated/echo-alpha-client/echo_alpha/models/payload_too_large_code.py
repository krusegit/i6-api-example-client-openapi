from enum import StrEnum


class PayloadTooLargeCode(StrEnum):
    PAYLOADTOOLARGE = "PayloadTooLarge"

    def __str__(self) -> str:
        return str(self.value)
