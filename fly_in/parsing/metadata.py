"""Parsing and validation of the [key=value ...] metadata blocks."""

from fly_in.errors import MapParseError
from fly_in.models.zone_type import ZoneType


class MetadataBlock:
    """Key-value metadata attached to a zone or connection line.

    Attributes:
        _values: Raw metadata values indexed by key.
        _line_number: Line of the map file the block comes from.
    """
    def __init__(self, values: dict[str, str], line_number: int) -> None:
        """Store the metadata values and their source line.

        Args:
            values: Raw metadata values indexed by key.
            line_number: Line of the map file the block comes from.
        """
        self._values = values
        self._line_number = line_number

    @classmethod
    def parse(cls, content: str, line_number: int) -> "MetadataBlock":
        """Build a block from the text between the brackets.

        Args:
            content: Text inside the brackets, e.g. "zone=normal color=red".
            line_number: Line of the map file, used in error messages.

        Returns:
            The parsed metadata block.

        Raises:
            MapParseError: If an entry is not key=value or a key is
                repeated.
        """
        values: dict[str, str] = {}
        for entry in content.split():
            key, separator, value = entry.partition("=")
            if not key or not separator or not value:
                raise MapParseError(
                    line_number,
                    f"invalid metadata entry '{entry}', expected key=value")
            if key in values:
                raise MapParseError(line_number,
                                    f"duplicate metadata key '{key}'")

            values[key] = value

        return cls(values, line_number)

    @classmethod
    def split_line(
        cls, text: str, line_number: int
    ) -> tuple[str, "MetadataBlock"]:
        """Split a line into its main part and its metadata block.

        Args:
            text: Line content after the prefix, e.g. "hub 0 0 [color=red]".
            line_number: Line of the map file, used in error messages.

        Returns:
            The text before the brackets and the parsed block, which is
            empty when the line has no brackets.

        Raises:
            MapParseError: If the brackets are unbalanced, repeated or
                followed by extra text.
        """
        main_part, bracket, rest = text.partition("[")
        if not bracket:
            if ']' in main_part:
                raise MapParseError(line_number, "unexpected ']' without '['")
            return (main_part.strip(), cls({}, line_number))
        rest = rest.rstrip()
        if rest.count("[") > 0 or rest.count("]") > 1:
            raise MapParseError(line_number,
                                "only one metadata block is allowed")
        if not rest.endswith("]"):
            if "]" in rest:
                raise MapParseError(line_number,
                                    "unexpected text after metadata block")
            raise MapParseError(line_number,
                                "unclosed metadata block, missing ']'")
        content = rest[:-1]
        return (main_part.strip(), cls.parse(content, line_number))

    def check_allowed(self, allowed: set[str]) -> None:
        """Check that every key of the block is allowed on this line.

        Args:
            allowed: Keys accepted for this type of line.

        Raises:
            MapParseError: If the block contains an unknown key.
        """
        for key in self._values:
            if key not in allowed:
                raise MapParseError(self._line_number,
                                    f"unknown metadata key '{key}'")

    def get_text(self, key: str) -> str | None:
        """Return a free-text value.

        Args:
            key: Metadata key to read.

        Returns:
            The value, or None if the key is absent.
        """
        return self._values.get(key)

    def get_positive_int(self, key: str, default: int) -> int:
        """Return a value that must be a positive integer.

        Args:
            key: Metadata key to read.
            default: Value returned when the key is absent.

        Returns:
            The integer value, or default if the key is absent.

        Raises:
            MapParseError: If the value is not a positive integer.
        """
        if key not in self._values:
            return default
        raw_value = self._values[key]
        if not raw_value.isdigit():
            raise MapParseError(self._line_number,
                                f"'{key}' must be a positive integer, "
                                f"got '{raw_value}'")
        number = int(raw_value)
        if number == 0:
            raise MapParseError(self._line_number,
                                f"'{key}' must be a positive integer, "
                                f"got '{raw_value}'")
        return number

    def get_zone_type(self) -> ZoneType:
        """Return the zone type declared with zone=<type>.

        Returns:
            The zone type, or ZoneType.NORMAL if the key is absent.

        Raises:
            MapParseError: If the type is not a valid zone type.
        """
        if "zone" not in self._values:
            return ZoneType.NORMAL
        raw_value = self._values["zone"]
        try:
            return ZoneType(raw_value)
        except ValueError:
            raise MapParseError(self._line_number,
                                f"invalid zone type '{raw_value}'") from None
