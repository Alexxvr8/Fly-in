"""Tests of the map parser and the metadata blocks."""

from pathlib import Path

import pytest

from fly_in.errors import FlyInError, MapParseError
from fly_in.models.zone import Zone
from fly_in.models.zone_type import ZoneType
from fly_in.parsing.map_parser import MapParser

MAPS_DIR = Path(__file__).resolve().parent.parent / "maps"
INVALID_DIR = MAPS_DIR / "custom" / "invalid"

SUBJECT_MAPS: list[tuple[str, int]] = [
    ("easy/01_linear_path.txt", 2),
    ("easy/02_simple_fork.txt", 4),
    ("easy/03_basic_capacity.txt", 4),
    ("medium/01_dead_end_trap.txt", 5),
    ("medium/02_circular_loop.txt", 6),
    ("medium/03_priority_puzzle.txt", 5),
    ("hard/01_maze_nightmare.txt", 8),
    ("hard/02_capacity_hell.txt", 12),
    ("hard/03_ultimate_challenge.txt", 15),
    ("challenger/01_the_impossible_dream.txt", 25),
]

INVALID_CASES: list[tuple[list[str], int, str]] = [
    (["hub: a 0 0"], 1,
     "the first line must be 'nb_drones: <positive_integer>'"),
    (["nb_drones: 0"], 1,
     "nb_drones must be a positive integer, got '0'"),
    (["nb_drones: -3"], 1,
     "nb_drones must be a positive integer, got '-3'"),
    (["nb_drones: abc"], 1,
     "nb_drones must be a positive integer, got 'abc'"),
    (["nb_drones: 1", "nb_drones: 2"], 2,
     "nb_drones is defined more than once"),
    (["nb_drones 1"], 1,
     "invalid line, expected '<type>: <content>'"),
    (["nb_drones: 1", "drone: d1"], 2,
     "unknown line type 'drone'"),
    (["nb_drones: 1", "start_hub: s 0 0", "start_hub: t 1 0"], 3,
     "start_hub is defined more than once"),
    (["nb_drones: 1", "end_hub: e 0 0", "end_hub: f 1 0"], 3,
     "end_hub is defined more than once"),
    (["nb_drones: 1", "hub: a 0 0", "hub: a 1 0"], 3,
     "duplicate zone name 'a'"),
    (["nb_drones: 1", "hub: a-b 0 0"], 2,
     "zone name 'a-b' cannot contain '-'"),
    (["nb_drones: 1", "hub: a 0"], 2,
     "zone definition must be '<name> <x> <y>'"),
    (["nb_drones: 1", "hub: a 0 0 0"], 2,
     "zone definition must be '<name> <x> <y>'"),
    (["nb_drones: 1", "hub: a 1.5 0"], 2,
     "coordinates must be integers, got '1.5 0'"),
    (["nb_drones: 1", "hub: a 0 0 [zone=fast]"], 2,
     "invalid zone type 'fast'"),
    (["nb_drones: 1", "hub: a 0 0 [max_drones=0]"], 2,
     "'max_drones' must be a positive integer, got '0'"),
    (["nb_drones: 1", "hub: a 0 0 [speed=3]"], 2,
     "unknown metadata key 'speed'"),
    (["nb_drones: 1", "hub: a 0 0 [color]"], 2,
     "invalid metadata entry 'color', expected key=value"),
    (["nb_drones: 1", "hub: a 0 0 [color=red color=blue]"], 2,
     "duplicate metadata key 'color'"),
    (["nb_drones: 1", "hub: a 0 0 [zone=normal"], 2,
     "unclosed metadata block, missing ']'"),
    (["nb_drones: 1", "hub: a 0 0 [zone=normal] [color=red]"], 2,
     "only one metadata block is allowed"),
    (["nb_drones: 1", "hub: a 0 0 zone=normal]"], 2,
     "unexpected ']' without '['"),
    (["nb_drones: 1", "hub: a 0 0 [zone=normal] extra"], 2,
     "unexpected text after metadata block"),
    (["nb_drones: 1", "hub: a 0 0", "connection: a-zz"], 3,
     "unknown zone 'zz' in connection"),
    (["nb_drones: 1", "hub: a 0 0", "connection: a-a"], 3,
     "a connection cannot link a zone to itself"),
    (["nb_drones: 1", "hub: a 0 0", "hub: b 1 0", "connection: a-b-a"], 4,
     "connection must be '<zone1>-<zone2>'"),
    (["nb_drones: 1", "hub: a 0 0", "hub: b 1 0", "connection: a-b",
      "connection: a-b"], 5,
     "duplicate connection 'a-b'"),
    (["nb_drones: 1", "hub: a 0 0", "hub: b 1 0", "connection: a-b",
      "connection: b-a"], 5,
     "duplicate connection 'b-a'"),
    (["nb_drones: 1", "hub: a 0 0", "hub: b 1 0",
      "connection: a-b [max_link_capacity=0]"], 4,
     "'max_link_capacity' must be a positive integer, got '0'"),
    (["nb_drones: 1", "hub: a 0 0", "hub: b 1 0",
      "connection: a-b [max_drones=2]"], 4,
     "unknown metadata key 'max_drones'"),
    (["nb_drones: 1", "end_hub: e 0 0"], 2,
     "missing start_hub"),
    (["nb_drones: 1", "start_hub: s 0 0"], 2,
     "missing end_hub"),
    ([], 0,
     "missing 'nb_drones' line"),
    (["# only a comment", ""], 2,
     "missing 'nb_drones' line"),
]


def test_minimal_map_summary(parser: MapParser,
                             minimal_map: list[str]) -> None:
    """Check the global values of the minimal map."""
    drone_map = parser.parse_lines(minimal_map)
    assert drone_map.nb_drones == 2
    assert len(drone_map.zones) == 3
    assert len(drone_map.connections) == 2
    assert drone_map.start_name == "start"
    assert drone_map.end_name == "goal"


def test_zone_fields(parser: MapParser, minimal_map: list[str]) -> None:
    """Check that every zone field ends up in the right attribute."""
    drone_map = parser.parse_lines(minimal_map)
    assert drone_map.zones["mid"] == Zone(
        "mid", 1, -1, ZoneType.RESTRICTED, None, 2)
    assert drone_map.start.color == "green"
    assert drone_map.end.zone_type is ZoneType.NORMAL


def test_connection_fields(parser: MapParser,
                           minimal_map: list[str]) -> None:
    """Check link capacities and the original order of connection names."""
    drone_map = parser.parse_lines(minimal_map)
    connections = drone_map.connections
    assert connections[0].max_link_capacity == 1
    assert connections[1].max_link_capacity == 3
    assert connections[1].name == "mid-goal"


def test_comments_and_blank_lines_are_ignored(
        parser: MapParser, minimal_map: list[str]) -> None:
    """Check that comments and blank lines do not change the result."""
    expected = parser.parse_lines(minimal_map)
    noisy_lines = ["# test map", "", "   ", minimal_map[0],
                   f"{minimal_map[1]}  # base", *minimal_map[2:]]
    assert parser.parse_lines(noisy_lines) == expected


def test_capacity_ignored_on_start_and_end(parser: MapParser) -> None:
    """Check that max_drones is ignored on the start and end hubs."""
    drone_map = parser.parse_lines([
        "nb_drones: 1",
        "start_hub: s 0 0 [max_drones=0]",
        "end_hub: e 1 0 [max_drones=abc]",
    ])
    assert drone_map.nb_drones == 1


def test_parser_can_be_reused(parser: MapParser,
                              minimal_map: list[str]) -> None:
    """Check that parsing twice with the same parser gives the same map."""
    first_map = parser.parse_lines(minimal_map)
    second_map = parser.parse_lines(minimal_map)
    assert first_map == second_map


@pytest.mark.parametrize("relative_path, nb_drones", SUBJECT_MAPS)
def test_subject_maps(parser: MapParser, relative_path: str,
                      nb_drones: int) -> None:
    """Check that every map shipped with the subject is parsed."""
    drone_map = parser.parse_file(str(MAPS_DIR / relative_path))
    assert drone_map.nb_drones == nb_drones


@pytest.mark.parametrize("lines, line_number, reason", INVALID_CASES)
def test_invalid_lines(parser: MapParser, lines: list[str],
                       line_number: int, reason: str) -> None:
    """Check that each invalid map fails on the right line and reason."""
    with pytest.raises(MapParseError) as info:
        parser.parse_lines(lines)
    assert info.value.line_number == line_number
    assert info.value.reason == reason


@pytest.mark.parametrize("map_path", sorted(INVALID_DIR.glob("*.txt")),
                         ids=lambda path: path.name)
def test_invalid_map_files(parser: MapParser, map_path: Path) -> None:
    """Check that every file in maps/custom/invalid is rejected."""
    with pytest.raises(MapParseError):
        parser.parse_file(str(map_path))


def test_missing_file(parser: MapParser, tmp_path: Path) -> None:
    """Check the error for a file that does not exist."""
    with pytest.raises(FlyInError, match="No such file"):
        parser.parse_file(str(tmp_path / "missing.txt"))


def test_directory_instead_of_file(parser: MapParser,
                                   tmp_path: Path) -> None:
    """Check the error when the path is a directory."""
    with pytest.raises(FlyInError, match="Is a directory"):
        parser.parse_file(str(tmp_path))


def test_binary_file(parser: MapParser, tmp_path: Path) -> None:
    """Check the error for a file that is not valid UTF-8 text."""
    binary_path = tmp_path / "image.bin"
    binary_path.write_bytes(b"\xff\xfe\x00\x81")
    with pytest.raises(FlyInError, match="not a valid text file"):
        parser.parse_file(str(binary_path))
