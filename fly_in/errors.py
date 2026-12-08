"""..."""


class FlyInError(Exception):
    """..."""


class MapParseError(FlyInError):
    """..."""

    def __init__(self, line_number: int, reason: str) -> None:
        self.line_number = line_number
        self.reason = reason
        super().__init__(f"line {line_number}: {reason}")


class UnsolvableMapError(FlyInError):
    """..."""
