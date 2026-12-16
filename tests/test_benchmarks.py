"""Benchmarks of the subject: turn margins and running times."""

import math
import time
from pathlib import Path

import pytest

from fly_in.graph.graph import Graph
from fly_in.parsing.map_parser import MapParser
from fly_in.planning.planner import Planner
from fly_in.simulation.plan import Plan
from fly_in.simulation.validator import PlanValidator

MAPS_DIR = Path(__file__).resolve().parent.parent / "maps"
MAX_SECONDS = 5.0

SUBJECT_OPTIMUM: list[tuple[str, int]] = [
    ("easy/01_linear_path.txt", 4),
    ("easy/02_simple_fork.txt", 4),
    ("easy/03_basic_capacity.txt", 4),
    ("medium/01_dead_end_trap.txt", 8),
    ("medium/02_circular_loop.txt", 10),
    ("medium/03_priority_puzzle.txt", 6),
    ("hard/01_maze_nightmare.txt", 13),
    ("hard/02_capacity_hell.txt", 16),
    ("hard/03_ultimate_challenge.txt", 26),
]
CHALLENGER = ("challenger/01_the_impossible_dream.txt", 43)


def timed_plan(lines: list[str]) -> tuple[Plan, float]:
    """Parse, plan and validate a map, measuring the time it takes.

    Args:
        lines: Lines of the map.

    Returns:
        The validated plan and the seconds spent.
    """
    start = time.perf_counter()
    graph = Graph(MapParser().parse_lines(lines))
    plan = Planner(graph).plan()
    PlanValidator(graph).validate(plan)
    return plan, time.perf_counter() - start


def read_map(relative_path: str) -> list[str]:
    """Read a map of the maps folder.

    Args:
        relative_path: Path of the map inside the maps folder.

    Returns:
        The lines of the map.
    """
    return (MAPS_DIR / relative_path).read_text().splitlines()


@pytest.mark.parametrize("relative_path, optimum", SUBJECT_OPTIMUM)
def test_within_margin(relative_path: str, optimum: int) -> None:
    """Every subject map stays within 25% of its optimum (required)."""
    plan, _ = timed_plan(read_map(relative_path))
    assert plan.nb_turns <= math.ceil(1.25 * optimum)


@pytest.mark.parametrize("relative_path, optimum", SUBJECT_OPTIMUM)
def test_exact_optimum(relative_path: str, optimum: int) -> None:
    """Every subject map reaches its exact optimum (bonus)."""
    plan, _ = timed_plan(read_map(relative_path))
    assert plan.nb_turns == optimum


@pytest.mark.parametrize("relative_path, optimum", SUBJECT_OPTIMUM)
def test_subject_map_is_fast(relative_path: str, optimum: int) -> None:
    """Every subject map is solved in well under a second."""
    _, seconds = timed_plan(read_map(relative_path))
    assert seconds < 1.0


def test_challenger() -> None:
    """The Impossible Dream reaches 43 turns in reasonable time."""
    relative_path, optimum = CHALLENGER
    plan, seconds = timed_plan(read_map(relative_path))
    assert plan.nb_turns == optimum
    assert seconds < MAX_SECONDS


def test_many_drones_on_one_link() -> None:
    """200 drones queued on a single link do not take ages."""
    plan, seconds = timed_plan([
        "nb_drones: 200", "start_hub: s 0 0", "end_hub: e 1 0",
        "connection: s-e"])
    assert plan.nb_turns == 200
    assert seconds < MAX_SECONDS


def test_many_drones_on_hard_map() -> None:
    """A hard map with 100 drones is still solved in reasonable time."""
    lines = read_map("hard/02_capacity_hell.txt")
    lines = ["nb_drones: 100" if line.startswith("nb_drones:") else line
             for line in lines]
    _, seconds = timed_plan(lines)
    assert seconds < 3 * MAX_SECONDS
