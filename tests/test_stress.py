"""Stress test: random maps, every plan checked by the validator."""

import random

import pytest

from fly_in.errors import UnsolvableMapError
from fly_in.graph.graph import Graph
from fly_in.graph.shortest_path import ShortestPaths
from fly_in.parsing.map_parser import MapParser
from fly_in.planning.planner import Planner
from fly_in.simulation.validator import PlanValidator

SEEDS = range(100)
ZONE_TYPES = ["normal", "normal", "normal", "restricted", "priority",
              "blocked"]


def random_map(seed: int) -> list[str]:
    """Build a random map, the same one for the same seed.

    Args:
        seed: Seed of the random generator.

    Returns:
        The lines of a map with up to 8 hubs, random zone types and
        capacities, and random connections (it may have no solution).
    """
    rng = random.Random(seed)
    names = [f"z{index}" for index in range(rng.randint(1, 8))]
    lines = [f"nb_drones: {rng.randint(1, 6)}",
             "start_hub: start 0 0",
             f"end_hub: goal {len(names) + 1} 0"]
    for index, name in enumerate(names, start=1):
        zone_type = rng.choice(ZONE_TYPES)
        max_drones = rng.randint(1, 3)
        lines.append(f"hub: {name} {index} {rng.randint(-3, 3)} "
                     f"[zone={zone_type} max_drones={max_drones}]")

    every_zone = ["start"] + names + ["goal"]
    pairs = [(a, b) for position, a in enumerate(every_zone)
             for b in every_zone[position + 1:]]
    for zone_a, zone_b in rng.sample(pairs, rng.randint(1, len(pairs))):
        capacity = rng.randint(1, 3)
        lines.append(f"connection: {zone_a}-{zone_b} "
                     f"[max_link_capacity={capacity}]")
    return lines


@pytest.mark.parametrize("seed", SEEDS)
def test_random_map(seed: int) -> None:
    """A random map gets a valid optimal plan, or a clean error.

    The plan is optimal when one turn less is not enough to carry every
    drone, which the planner itself can check.
    """
    graph = Graph(MapParser().parse_lines(random_map(seed)))
    planner = Planner(graph)
    try:
        plan = planner.plan()
    except UnsolvableMapError:
        with pytest.raises(UnsolvableMapError):
            ShortestPaths(graph).path(graph.start, graph.end)
        return

    PlanValidator(graph).validate(plan)
    shortest = ShortestPaths(graph)
    distances_from = shortest.distances_from(graph.start)
    distances_to = shortest.distances_to(graph.end)
    lowest = distances_from[graph.end]
    assert plan.nb_turns >= lowest
    if plan.nb_turns > lowest:
        assert not planner._try_horizon(plan.nb_turns - 1, distances_from,
                                        distances_to)
