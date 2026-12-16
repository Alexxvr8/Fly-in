"""Parser that turns a map file into a DroneMap."""

from fly_in.errors import FlyInError, MapParseError
from fly_in.models.connection import Connection
from fly_in.models.drone_map import DroneMap
from fly_in.models.zone import Zone
from fly_in.parsing.metadata import MetadataBlock

ZONE_KEYS = {"zone", "color", "max_drones"}
CONNECTION_KEYS = {"max_link_capacity"}


class MapParser:
    """Line-by-line parser of Fly-in map files.

    The parser keeps the state read so far (zones, connections, start
    and end hubs) because each line is validated against the previous
    ones.

    Attributes:
        _nb_drones: Number of drones, or None until the line is read.
        _zones: Zones read so far, indexed by name.
        _connections: Connections read so far, in file order.
        _connection_keys: Keys of the connections, to detect duplicates.
        _start_name: Name of the start hub, or None until it is read.
        _end_name: Name of the end hub, or None until it is read.
    """

    def __init__(self) -> None:
        """Create a parser with an empty state."""
        self._reset()

    def _reset(self) -> None:
        """Clear the state so the parser can read a new map."""
        self._nb_drones: int | None = None
        self._zones: dict[str, Zone] = {}
        self._connections: list[Connection] = []
        self._connection_keys: set[frozenset[str]] = set()
        self._start_name: str | None = None
        self._end_name: str | None = None

    @staticmethod
    def _strip_comment(raw_line: str) -> str:
        """Remove the comment and the surrounding whitespace of a line.

        Args:
            raw_line: Line as read from the file.

        Returns:
            The useful part of the line, or an empty string if nothing
            is left.
        """
        return raw_line.partition("#")[0].strip()

    def _parse_nb_drones(self, content: str, line_number: int) -> None:
        """Read the number of drones.

        Args:
            content: Text after "nb_drones:", e.g. "5".
            line_number: Line of the map file, used in error messages.

        Raises:
            MapParseError: If the value is not a positive integer.
        """
        if not content.isdigit() or int(content) == 0:
            raise MapParseError(
                line_number,
                f"nb_drones must be a positive integer, got '{content}'")
        self._nb_drones = int(content)

    def _parse_zone(
        self, prefix: str, content: str, line_number: int
    ) -> None:
        """Read a start_hub, end_hub or hub line and store the zone.

        Args:
            prefix: Type of the line: "start_hub", "end_hub" or "hub".
            content: Text after the prefix, e.g. "roof1 3 4 [zone=normal]".
            line_number: Line of the map file, used in error messages.

        Raises:
            MapParseError: If the zone definition, its name, its
                coordinates or its metadata are invalid, or if the start
                or end hub is defined twice.
        """
        main_part, block = MetadataBlock.split_line(content, line_number)
        block.check_allowed(ZONE_KEYS)
        parts = main_part.split()
        if len(parts) != 3:
            raise MapParseError(
                line_number, "zone definition must be '<name> <x> <y>'")

        name = parts[0]
        if "-" in name:
            raise MapParseError(
                line_number, f"zone name '{name}' cannot contain '-'")
        if name in self._zones:
            raise MapParseError(
                line_number, f"duplicate zone name '{name}'")

        try:
            x = int(parts[1])
            y = int(parts[2])
        except ValueError:
            raise MapParseError(
                line_number,
                f"coordinates must be integers, got '{parts[1]} {parts[2]}'"
            ) from None

        if prefix == "hub":
            max_drones = block.get_positive_int("max_drones", 1)
        else:
            max_drones = 1

        zone = Zone(name, x, y, block.get_zone_type(),
                    block.get_text("color"), max_drones)
        if prefix == "start_hub":
            if self._start_name is not None:
                raise MapParseError(
                    line_number, "start_hub is defined more than once")
            self._start_name = name
        if prefix == "end_hub":
            if self._end_name is not None:
                raise MapParseError(
                    line_number, "end_hub is defined more than once")
            self._end_name = name

        self._zones[name] = zone

    def _parse_connection(self, content: str, line_number: int) -> None:
        """Read a connection line and store the connection.

        Args:
            content: Text after "connection:", e.g. "a-b".
            line_number: Line of the map file, used in error messages.

        Raises:
            MapParseError: If the syntax is invalid, a zone is unknown,
                the connection links a zone to itself or is duplicated.
        """
        main_part, block = MetadataBlock.split_line(content, line_number)
        block.check_allowed(CONNECTION_KEYS)
        names = main_part.split("-")
        if (len(names) != 2 or not names[0] or not names[1]
                or " " in names[0] or " " in names[1]):
            raise MapParseError(
                line_number, "connection must be '<zone1>-<zone2>'")
        for name in names:
            if name not in self._zones:
                raise MapParseError(
                    line_number, f"unknown zone '{name}' in connection")
        if names[0] == names[1]:
            raise MapParseError(
                line_number, "a connection cannot link a zone to itself")

        connection = Connection(
            names[0], names[1],
            block.get_positive_int("max_link_capacity", 1))
        if connection.key in self._connection_keys:
            raise MapParseError(
                line_number, f"duplicate connection '{connection.name}'")

        self._connections.append(connection)
        self._connection_keys.add(connection.key)

    def _parse_line(self, line: str, line_number: int) -> None:
        """Send a clean line to the method that handles its type.

        Args:
            line: Line without comment nor surrounding whitespace.
            line_number: Line of the map file, used in error messages.

        Raises:
            MapParseError: If the line has no type, has an unknown type,
                or nb_drones is missing or repeated.
        """
        prefix, separator, content = line.partition(":")
        prefix = prefix.strip()
        content = content.strip()

        if not separator:
            raise MapParseError(
                line_number, "invalid line, expected '<type>: <content>'")
        if self._nb_drones is None:
            if prefix != "nb_drones":
                raise MapParseError(
                    line_number,
                    "the first line must be 'nb_drones: <positive_integer>'")
            self._parse_nb_drones(content, line_number)
            return

        match prefix:
            case "nb_drones":
                raise MapParseError(
                    line_number, "nb_drones is defined more than once")
            case "start_hub" | "end_hub" | "hub":
                self._parse_zone(prefix, content, line_number)
            case "connection":
                self._parse_connection(content, line_number)
            case _:
                raise MapParseError(
                    line_number, f"unknown line type '{prefix}'")

    def _build_map(self, line_count: int) -> DroneMap:
        """Check that the map is complete and build it.

        Args:
            line_count: Number of lines of the file, used in error
                messages.

        Returns:
            The complete map.

        Raises:
            MapParseError: If the file is empty, or if nb_drones, the
                start hub or the end hub is missing.
        """
        if line_count == 0:
            raise MapParseError(1, "the map file is empty")

        nb_drones = self._nb_drones
        start_name = self._start_name
        end_name = self._end_name

        if nb_drones is None:
            raise MapParseError(line_count, "missing 'nb_drones' line")
        if start_name is None:
            raise MapParseError(line_count, "missing start_hub")
        if end_name is None:
            raise MapParseError(line_count, "missing end_hub")
        return DroneMap(nb_drones, self._zones, self._connections,
                        start_name, end_name)

    def parse_lines(self, lines: list[str]) -> DroneMap:
        """Parse a map given as a list of lines.

        Args:
            lines: Lines of the map file, with or without newlines.

        Returns:
            The parsed map.

        Raises:
            MapParseError: If any line is invalid or the map is
                incomplete.
        """
        self._reset()
        for line_number, raw_line in enumerate(lines, start=1):
            line = self._strip_comment(raw_line)
            if not line:
                continue
            self._parse_line(line, line_number)

        return self._build_map(len(lines))

    def parse_file(self, path: str) -> DroneMap:
        """Read a map file and parse it.

        Args:
            path: Path to the map file.

        Returns:
            The parsed map.

        Raises:
            FlyInError: If the file cannot be read or is not text.
            MapParseError: If the content of the map is invalid.
        """
        try:
            with open(path, encoding="utf-8") as map_file:
                lines = map_file.readlines()
        except OSError as error:
            raise FlyInError(
                f"cannot read '{path}': {error.strerror}") from None
        except UnicodeDecodeError:
            raise FlyInError(
                f"'{path}' is not a valid text file") from None
        return self.parse_lines(lines)
