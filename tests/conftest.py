"""Shared pytest fixtures for the Fly-in test suite."""

import pytest

from fly_in.parsing.map_parser import MapParser


@pytest.fixture
def parser() -> MapParser:
    """Provide a fresh map parser.

    Returns:
        A new MapParser with an empty state.
    """
    return MapParser()


@pytest.fixture
def minimal_map() -> list[str]:
    """Provide a small valid map that uses every parser feature.

    Returns:
        The lines of a map with metadata, a negative coordinate, a
        restricted zone and zone and link capacities.
    """
    return [
        "nb_drones: 2",
        "start_hub: start 0 0 [color=green]",
        "hub: mid 1 -1 [zone=restricted max_drones=2]",
        "end_hub: goal 2 0",
        "connection: start-mid",
        "connection: mid-goal [max_link_capacity=3]",
    ]
