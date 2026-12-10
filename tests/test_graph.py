"""Tests of the graph and of the shortest path computations."""

from pathlib import Path

import pytest

from fly_in.errors import UnsolvableMapError
from fly_in.graph.graph import Graph
from fly_in.graph.shortest_path import ShortestPaths
from fly_in.parsing.map_parser import MapParser

MAPS_DIR = Path(__file__).resolve().parent.parent / "maps"
EXAMPLE_MAP = MAPS_DIR / "custom" / "valid" / "subject_example.txt"
UNSOLVABLE_DIR = MAPS_DIR / "custom" / "unsolvable"

SUBJECT_MIN_TURNS: list[tuple[str, int]] = [
    ("easy/01_linear_path.txt", 3),
    ("easy/02_simple_fork.txt", 3),
    ("easy/03_basic_capacity.txt", 3),
    ("medium/01_dead_end_trap.txt", 4),
    ("medium/02_circular_loop.txt", 5),
    ("medium/03_priority_puzzle.txt", 4),
    ("hard/01_maze_nightmare.txt", 6),
    ("hard/02_capacity_hell.txt", 5),
    ("hard/03_ultimate_challenge.txt", 12),
    ("challenger/01_the_impossible_dream.txt", 19),
]

TIE_MAP: list[str] = [
    "nb_drones: 1",
    "start_hub: s 0 0",
    "hub: a 1 1",
    "hub: p 1 -1 [zone=priority]",
    "end_hub: e 2 0",
    "connection: s-a",
    "connection: s-p",
    "connection: a-e",
    "connection: p-e",
]


@pytest.fixture
def example_graph(parser: MapParser) -> Graph:
    """Provide the graph of the example map from the subject.

    Args:
        parser: Fresh map parser.

    Returns:
        The graph of maps/custom/valid/subject_example.txt.
    """
    return Graph(parser.parse_file(str(EXAMPLE_MAP)))


def test_blocked_zone_is_removed(example_graph: Graph) -> None:
    """Check that blocked zones are not part of the graph."""
    assert "obstacleX" not in example_graph.zone_names()
    assert len(example_graph.zone_names()) == 6


def test_neighbors(example_graph: Graph) -> None:
    """Check the neighbors of a zone, in file order."""
    hub_neighbors = [name for name, _ in example_graph.neighbors("hub")]
    tunnel_neighbors = [
        name for name, _ in example_graph.neighbors("tunnelB")]
    assert hub_neighbors == ["roof1", "corridorA"]
    assert tunnel_neighbors == ["corridorA", "goal"]


def test_entry_cost(example_graph: Graph) -> None:
    """Check that only restricted zones cost 2 turns to enter."""
    assert example_graph.entry_cost("roof1") == 2
    assert example_graph.entry_cost("corridorA") == 1
    assert example_graph.entry_cost("goal") == 1


def test_capacity(example_graph: Graph) -> None:
    """Check zone capacities, unlimited for the start and end hubs."""
    assert example_graph.capacity("corridorA") == 2
    assert example_graph.capacity("roof1") == 1
    assert example_graph.capacity("hub") == 5
    assert example_graph.capacity("goal") == 5


def test_is_priority(example_graph: Graph) -> None:
    """Check the detection of priority zones."""
    assert example_graph.is_priority("corridorA")
    assert not example_graph.is_priority("roof2")


def test_blocked_start_and_end_are_usable(parser: MapParser) -> None:
    """Check that blocked start and end hubs are still usable."""
    graph = Graph(parser.parse_lines([
        "nb_drones: 1",
        "start_hub: s 0 0 [zone=blocked]",
        "end_hub: e 1 0 [zone=blocked]",
        "connection: s-e",
    ]))
    assert ShortestPaths(graph).path("s", "e") == ["s", "e"]


def test_distances_from(example_graph: Graph) -> None:
    """Check the minimum turns from the start hub to every zone."""
    distances = ShortestPaths(example_graph).distances_from("hub")
    assert distances == {"hub": 0, "corridorA": 1, "roof1": 2,
                         "tunnelB": 2, "roof2": 3, "goal": 3}


def test_distances_to(example_graph: Graph) -> None:
    """Check the minimum turns from every zone to the end hub."""
    distances = ShortestPaths(example_graph).distances_to("goal")
    assert distances == {"goal": 0, "roof2": 1, "tunnelB": 1,
                         "roof1": 2, "corridorA": 2, "hub": 3}


def test_costs_depend_on_direction(example_graph: Graph) -> None:
    """Check that the cost is paid when entering a zone, not leaving it."""
    shortest = ShortestPaths(example_graph)
    assert shortest.distances_from("hub")["roof1"] == 2
    assert shortest.distances_from("roof1")["hub"] == 1


def test_path(example_graph: Graph) -> None:
    """Check the fastest path of the example map."""
    route = ShortestPaths(example_graph).path("hub", "goal")
    assert route == ["hub", "corridorA", "tunnelB", "goal"]


def test_priority_breaks_ties(parser: MapParser) -> None:
    """Check that priority zones win between equally fast paths."""
    graph = Graph(parser.parse_lines(TIE_MAP))
    assert ShortestPaths(graph).path("s", "e") == ["s", "p", "e"]


@pytest.mark.parametrize("map_path", sorted(UNSOLVABLE_DIR.glob("*.txt")),
                         ids=lambda path: path.name)
def test_unsolvable_maps(parser: MapParser, map_path: Path) -> None:
    """Check that maps without a path to the end hub are detected."""
    graph = Graph(parser.parse_file(str(map_path)))
    with pytest.raises(UnsolvableMapError):
        ShortestPaths(graph).path(graph.start, graph.end)


@pytest.mark.parametrize("relative_path, min_turns", SUBJECT_MIN_TURNS)
def test_subject_maps_min_turns(parser: MapParser, relative_path: str,
                                min_turns: int) -> None:
    """Check the minimum turns of a single drone on the subject maps."""
    graph = Graph(parser.parse_file(str(MAPS_DIR / relative_path)))
    distances = ShortestPaths(graph).distances_from(graph.start)
    assert distances[graph.end] == min_turns
