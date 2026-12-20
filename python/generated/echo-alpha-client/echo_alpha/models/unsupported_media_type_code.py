from enum import StrEnum


class UnsupportedMediaTypeCode(StrEnum):
    UNSUPPORTEDMEDIATYPE = "UnsupportedMediaType"

    def __str__(self) -> str:
        return str(self.value)
