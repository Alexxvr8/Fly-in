"""..."""

from fly_in.errors import FlyInError, MapParseError
from fly_in.models.connection import Connection
from fly_in.models.drone_map import DroneMap
from fly_in.models.zone import Zone
from fly_in.parsing.metadata import MetadataBlock

ZONE_KEYS = {"zone", "color", "max_drones"}
CONNECTION_KEYS = {"max_link_capacity"}
ZONE_PREFIXES = {"start_hub", "end_hub", "hub"}


class MapParser:

    def __init__(self) -> None:
        self._reset()

    def _reset(self) -> None:
        self._nb_drones: int | None = None
        self._zones: dict[str, Zone] = {}
        self._connections: list[Connection] = []
        self._connections_keys: set[frozenset[str]] = set()
        self._start_name: str | None = None
        self._end_name: str | None = None

    @staticmethod
    def _strip_comment(raw_line: str) -> str:
        content, sep, comment = raw_line.partition("#")
        return content.strip()

    def _parse_nb_drones(self, content: str, line_number: int) -> None:
        if not content.isdigit():
            raise MapParseError(line_number, f"nb_drones must be a positive integer, got '{content}'")
        number = int(content)
        if number == 0:
            raise MapParseError(line_number, f"nb_drones must be a positive integer, got '{content}'")
        self._nb_drones = number

    def _parse_zone(
        self, prefix: str, content: str, line_number: int
    ) -> None:
        main_part, block = MetadataBlock.split_line(content, line_number)
        block.check_allowed(ZONE_KEYS)
        parts = main_part.split()
        if len(parts) != 3:
            raise MapParseError(line_number, "zone definition must be '<name> <x> <y>'")

        name = parts[0]
        if "-" in name:
            raise MapParseError(line_number, f"zone name '{name}' cannot contain '-'")
        if name in self._zones:
            raise MapParseError(line_number, f"duplicate zone name '{name}'")

        try:
            x = int(parts[1])
            y = int(parts[2])
        except ValueError:
            raise MapParseError(line_number, f"coordinates must be integers, got '{parts[1]} {parts[2]}'") from None

        if prefix == "hub":
            max_drones = block.get_positive_int("max_drones", 1)
        else:
            max_drones = 1

        zone = Zone(name, x, y, block.get_zone_type(), block.get_text("color"), max_drones)
        if prefix == "start_hub":
            if self._start_name is not None:
                raise MapParseError(line_number, "start_hub is defined more than once")
            self._start_name = name
        if prefix == "end_hub":
            if self._end_name is not None:
                raise MapParseError(line_number, "end_hub is defined more than once")
            self._end_name = name

        self._zones[name] = zone

    def _parse_connection(self, content: str, line_number: int) -> None:
        main_part, block = MetadataBlock.split_line(content, line_number)
        block.check_allowed(CONNECTION_KEYS)
        names = main_part.split("-")
        if len(names) != 2 or " " in names[0] or " " in names[1] or names[0] == "" or names[1] == "":
            raise MapParseError(line_number, "connection must be '<zone1>-<zone2>'")
        for name in names:
            if name not in self._zones:
                raise MapParseError(line_number, f"unknown zone '{name}' in connection")
        if names[0] == names[1]:
            raise MapParseError(line_number, "a connection cannot link a zone to itself")

        connection = Connection(names[0], names[1], block.get_positive_int("max_link_capacity", 1))
        if connection.key in self._connection_keys:
            raise MapParseError(line_number, f"duplicate connection '{connection.name}'")

        self._connections.append(connections)
        self._connections_keys.add(connections.key)

    def _parse_line(self, line: str, line_number: int) -> None:
        prefix, separator, content = line.partition(":")
        prefix = prefix.strip()
        content = content.strip()

        if separator != ":":
            raise MapParseError(line_number, "invalid line, expected '<type>: <content>'")
        if self._nb_drones is None:
            if prefix != "nb_drones":
                raise MapParseError(line_number, "the first line must be 'nb_drones: <positive_integer>'")
            self._parse_nb_drones(content, line_number)
            return

        match prefix:
            case "nb_drones":
                raise MapParseError(line_number, "nb_drones is defined more than once")
            case x if x in ZONE_PREFIXES:
                self._parse_zone(prefix, content, line_number)
            case "connection":
                self._parse_connection(content, line_number)
            case _:
                raise MapParseError(line_number, f"unknown line type '{prefix}'")

    def _build_map(self, line_count: int) -> DroneMap:
        nb_drones: int | None = self._nb_drones
        start_name: str | None = self._start_name
        end_name: str | None = self._end_name

        if nb_drones is None:
            raise MapParseError(line_count, "missing 'nb_drones' line")
        if start_name is None:
            raise MapParseError(line_count, "missing start_hub")
        if end_name is None:
            raise MapParseError(line_count, "missing end_hub")
        return DroneMap(nb_drones, self._zones, self._connections, start_name, end_name)

    def parse_lines(self, lines: list[str]) -> DroneMap:
        self._reset()
        for line_number, raw_line in enumerate(lines, start=1):
            line = self._strip_comment(raw_line)
            if line == "":
                continue
            self._parse_line(line, line_number)

        return self._build_map(len(lines))

    def parse_file(self, path: str) -> DroneMap:
        try:
            with open(path, encoding="utf-8") as map_file:
                lines = map_file.readlines()
        except OSError as error:
            raise FlyInError(f"cannot read '{path}': {error.strerror}") from None
        except UnicodeDecodeError:
            raise FlyInError(f"'{path}' is not a valid text file") from None
        return self.parse_lines(lines)
