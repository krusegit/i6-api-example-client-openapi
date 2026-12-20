from enum import StrEnum


class EchoStyle(StrEnum):
    PLAIN = "plain"
    SHOUT = "shout"
    WHISPER = "whisper"

    def __str__(self) -> str:
        return str(self.value)
