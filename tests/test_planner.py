"""Tests of the planner: optimal and valid plans on every map."""

from pathlib import Path

import pytest

from fly_in.errors import UnsolvableMapError
from fly_in.graph.graph import Graph
from fly_in.parsing.map_parser import MapParser
from fly_in.planning.planner import Planner
from fly_in.simulation.plan import Plan
from fly_in.simulation.validator import PlanValidator

MAPS_DIR = Path(__file__).resolve().parent.parent / "maps"
UNSOLVABLE_DIR = MAPS_DIR / "custom" / "unsolvable"

OPTIMUM: list[tuple[str, int]] = [
    ("easy/01_linear_path.txt", 4),
    ("easy/02_simple_fork.txt", 4),
    ("easy/03_basic_capacity.txt", 4),
    ("medium/01_dead_end_trap.txt", 8),
    ("medium/02_circular_loop.txt", 10),
    ("medium/03_priority_puzzle.txt", 6),
    ("hard/01_maze_nightmare.txt", 13),
    ("hard/02_capacity_hell.txt", 16),
    ("hard/03_ultimate_challenge.txt", 26),
    ("challenger/01_the_impossible_dream.txt", 43),
    ("custom/valid/subject_example.txt", 5),
    ("custom/valid/edge_single_drone.txt", 3),
    ("custom/valid/edge_direct_link.txt", 5),
    ("custom/valid/edge_bottleneck.txt", 12),
    ("custom/valid/edge_huge_capacity.txt", 2),
]


def solve(lines: list[str]) -> tuple[Graph, Plan]:
    """Parse a map given as lines, plan it and validate the plan.

    Args:
        lines: Lines of the map.

    Returns:
        The graph of the map and its validated plan.
    """
    graph = Graph(MapParser().parse_lines(lines))
    plan = Planner(graph).plan()
    PlanValidator(graph).validate(plan)
    return graph, plan


@pytest.mark.parametrize("relative_path, optimum", OPTIMUM)
def test_optimum(relative_path: str, optimum: int) -> None:
    """Check that every map is solved in its optimal number of turns."""
    graph = Graph(MapParser().parse_file(str(MAPS_DIR / relative_path)))
    plan = Planner(graph).plan()
    PlanValidator(graph).validate(plan)
    assert plan.nb_turns == optimum
    for turn in range(1, plan.nb_turns + 1):
        assert plan.moves(turn)


def test_single_drone() -> None:
    """Check a single drone on a linear path."""
    _, plan = solve(["nb_drones: 1", "start_hub: s 0 0", "hub: a 1 0",
                     "end_hub: e 2 0", "connection: s-a",
                     "connection: a-e"])
    assert plan.nb_turns == 2


def test_priority_breaks_ties() -> None:
    """Check that a priority zone wins between equally fast paths."""
    _, plan = solve(["nb_drones: 1", "start_hub: s 0 0", "hub: a 1 1",
                     "hub: p 1 -1 [zone=priority]", "end_hub: e 2 0",
                     "connection: s-a", "connection: s-p",
                     "connection: a-e", "connection: p-e"])
    route = [plan.position(1, turn).zone
             for turn in range(plan.nb_turns + 1)]
    assert route == ["s", "p", "e"]


def test_queue_on_restricted_zone() -> None:
    """Check two drones through a restricted zone with capacity 1."""
    _, plan = solve(["nb_drones: 2", "start_hub: s 0 0",
                     "hub: r 1 0 [zone=restricted]", "end_hub: e 2 0",
                     "connection: s-r", "connection: r-e"])
    assert plan.nb_turns == 4


def test_very_high_capacities() -> None:
    """Check that huge capacities behave as no limit at all."""
    _, plan = solve(["nb_drones: 50", "start_hub: s 0 0",
                     "hub: a 1 0 [max_drones=1000000]", "end_hub: e 2 0",
                     "connection: s-a [max_link_capacity=1000000]",
                     "connection: a-e [max_link_capacity=1000000]"])
    assert plan.nb_turns == 2


@pytest.mark.parametrize("map_path", sorted(UNSOLVABLE_DIR.glob("*.txt")),
                         ids=lambda path: path.name)
def test_unsolvable_maps(map_path: Path) -> None:
    """Check that maps without a path are reported."""
    graph = Graph(MapParser().parse_file(str(map_path)))
    with pytest.raises(UnsolvableMapError):
        Planner(graph).plan()
