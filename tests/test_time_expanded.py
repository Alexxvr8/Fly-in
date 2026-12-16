"""Tests of the time-expanded network."""

from pathlib import Path

import pytest

from fly_in.flow.max_flow import MaxFlow
from fly_in.flow.time_expanded import TimeExpandedNetwork, TimeNode
from fly_in.graph.graph import Graph
from fly_in.graph.shortest_path import ShortestPaths
from fly_in.parsing.map_parser import MapParser

MAPS_DIR = Path(__file__).resolve().parent.parent / "maps"

FLOW_CASES: list[tuple[str, int, int]] = [
    ("custom/valid/subject_example.txt", 3, 1),
    ("custom/valid/subject_example.txt", 4, 3),
    ("custom/valid/subject_example.txt", 5, 5),
    ("custom/valid/subject_example.txt", 6, 5),
    ("easy/01_linear_path.txt", 3, 1),
    ("easy/01_linear_path.txt", 4, 2),
    ("medium/03_priority_puzzle.txt", 5, 3),
    ("medium/03_priority_puzzle.txt", 6, 5),
]


def build(relative_path: str, horizon: int) -> TimeExpandedNetwork:
    """Build the time-expanded network of a map.

    Args:
        relative_path: Path of the map inside maps/.
        horizon: Number of turns.

    Returns:
        The time-expanded network of the map for that horizon.
    """
    graph = Graph(MapParser().parse_file(str(MAPS_DIR / relative_path)))
    shortest = ShortestPaths(graph)
    return TimeExpandedNetwork(graph, horizon,
                               shortest.distances_from(graph.start),
                               shortest.distances_to(graph.end))


@pytest.mark.parametrize("relative_path, horizon, expected", FLOW_CASES)
def test_max_flow_per_horizon(relative_path: str, horizon: int,
                              expected: int) -> None:
    """Check how many drones fit in a given number of turns."""
    expanded = build(relative_path, horizon)
    flow = MaxFlow(expanded.network).run(expanded.source, expanded.sink,
                                         100)
    assert flow == expected


def test_source_and_sink() -> None:
    """Check that the source and the sink are the right nodes."""
    expanded = build("custom/valid/subject_example.txt", 5)
    assert expanded.horizon == 5
    assert expanded.node_key(expanded.source) == TimeNode("in", "hub", 0)
    assert expanded.node_key(expanded.sink) == TimeNode("out", "goal", 5)


def test_useless_nodes_are_pruned() -> None:
    """Check that impossible zone-turn pairs and blocked zones are absent."""
    expanded = build("custom/valid/subject_example.txt", 5)
    keys = {expanded.node_key(node)
            for node in range(expanded.network.node_count)}
    assert TimeNode("in", "roof1", 2) in keys
    assert TimeNode("in", "roof1", 1) not in keys
    assert TimeNode("in", "roof1", 4) not in keys
    assert not any(key.name == "obstacleX" for key in keys)


def test_link_nodes_are_shared() -> None:
    """Check that a connection has one link node pair per turn."""
    expanded = build("custom/valid/subject_example.txt", 5)
    keys = [expanded.node_key(node)
            for node in range(expanded.network.node_count)]
    assert keys.count(TimeNode("link_in", "hub-roof1", 1)) == 1
    assert expanded.connection("hub-roof1").max_link_capacity == 1
