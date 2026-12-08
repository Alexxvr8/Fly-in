"""Exception hierarchy of the Fly-in project."""


class FlyInError(Exception):
    """Base class for every error raised by Fly-in."""


class MapParseError(FlyInError):
    """Raised when the map file has invalid syntax or content.

    Attributes:
        line_number: Line of the map file where the error was found.
        reason: Human-readable description of the problem.
    """

    def __init__(self, line_number: int, reason: str) -> None:
        """Store the error location and build its message.

        Args:
            line_number: Line of the map file where the error was found.
            reason: Human-readable description of the problem.
        """
        self.line_number = line_number
        self.reason = reason
        super().__init__(f"line {line_number}: {reason}")


class UnsolvableMapError(FlyInError):
    """Raised when no path connects the start hub to the end hub."""
