"""Tests of the plan model and of the plan validator."""

from pathlib import Path

import pytest

from fly_in.errors import InvalidPlanError
from fly_in.graph.graph import Graph
from fly_in.models.connection import Connection
from fly_in.parsing.map_parser import MapParser
from fly_in.simulation.plan import Plan, Position
from fly_in.simulation.validator import PlanValidator

EXAMPLE_MAP = (Path(__file__).resolve().parent.parent
               / "maps" / "custom" / "valid" / "subject_example.txt")

AIR = Connection("hub", "roof1")

GOOD_D1 = [Position("hub"), Position("corridorA"), Position("tunnelB"),
           Position("goal"), Position("goal")]
GOOD_D2 = [Position("hub"), Position("roof1", AIR), Position("roof1"),
           Position("roof2"), Position("goal")]

VALID_PLANS: list[tuple[str, list[list[Position]]]] = [
    ("two_paths", [GOOD_D1, GOOD_D2]),
    ("single_file_column", [
        [Position("hub"), Position("corridorA"), Position("tunnelB"),
         Position("goal"), Position("goal")],
        [Position("hub"), Position("hub"), Position("corridorA"),
         Position("tunnelB"), Position("goal")],
    ]),
    ("queue_on_restricted_link", [
        [Position("hub"), Position("roof1", AIR), Position("roof1"),
         Position("roof2"), Position("goal"), Position("goal")],
        [Position("hub"), Position("hub"), Position("roof1", AIR),
         Position("roof1"), Position("roof2"), Position("goal")],
    ]),
]

INVALID_PLANS: list[tuple[str, list[list[Position]], int, str]] = [
    ("wrong_drone_count", [GOOD_D1], 0,
     "plan has 1 drones, expected 2"),
    ("routes_of_different_length", [GOOD_D1, GOOD_D2[:-1]], 0,
     "drone D2 has 4 positions, expected 5"),
    ("wrong_start", [GOOD_D1, [Position("corridorA"), Position("tunnelB"),
                               Position("goal"), Position("goal"),
                               Position("goal")]], 0,
     "drone D2 does not start at the start hub"),
    ("not_delivered", [GOOD_D1, GOOD_D2[:-1] + [Position("roof2")]], 4,
     "drone D2 is not at the end hub after the last turn"),
    ("jump", [[Position("hub"), Position("tunnelB"), Position("goal"),
               Position("goal"), Position("goal")], GOOD_D2], 1,
     "drone D1 cannot move from 'hub' to 'tunnelB'"),
    ("no_transit", [GOOD_D1, [Position("hub"), Position("roof1"),
                              Position("roof2"), Position("goal"),
                              Position("goal")]], 1,
     "drone D2 must fly over a connection to enter restricted zone "
     "'roof1'"),
    ("stuck_in_air", [GOOD_D1, [Position("hub"), Position("roof1", AIR),
                                Position("roof1", AIR), Position("roof2"),
                                Position("goal")]], 2,
     "drone D2 must reach 'roof1' one turn after starting to fly to it"),
    ("transit_to_normal_zone", [
        [Position("hub"), Position("corridorA",
                                   Connection("hub", "corridorA")),
         Position("corridorA"), Position("tunnelB"), Position("goal")],
        GOOD_D2], 1,
     "drone D1 can only fly over a connection toward a restricted zone"),
    ("transit_over_wrong_connection", [
        GOOD_D1,
        [Position("hub"), Position("roof1", Connection("roof1", "roof2")),
         Position("roof1"), Position("roof2"), Position("goal")]], 1,
     "drone D2 cannot fly from 'hub' to 'roof1' over 'roof1-roof2'"),
    ("moved_after_delivery", [
        [Position("hub"), Position("corridorA"), Position("tunnelB"),
         Position("goal"), Position("tunnelB"), Position("goal")],
        GOOD_D2 + [Position("goal")]], 4,
     "drone D1 moved after being delivered"),
    ("zone_over_capacity", [
        [Position("hub"), Position("corridorA"), Position("tunnelB"),
         Position("tunnelB"), Position("goal")],
        [Position("hub"), Position("hub"), Position("corridorA"),
         Position("tunnelB"), Position("goal")]], 3,
     "zone 'tunnelB' holds 2 drones, capacity 1"),
    ("restricted_link_over_capacity", [GOOD_D2, GOOD_D2], 1,
     "connection 'hub-roof1' is used by 2 drones, capacity 1"),
    ("swap_on_link", [
        [Position("hub"), Position("corridorA"), Position("hub"),
         Position("corridorA"), Position("tunnelB"), Position("goal")],
        [Position("hub"), Position("hub"), Position("corridorA"),
         Position("tunnelB"), Position("goal"), Position("goal")]], 2,
     "connection 'hub-corridorA' is used by 2 drones, capacity 1"),
]


@pytest.fixture
def validator() -> PlanValidator:
    """Provide a validator for the example map with 2 drones.

    Returns:
        A PlanValidator for maps/custom/valid/subject_example.txt with
        nb_drones set to 2.
    """
    text = EXAMPLE_MAP.read_text(encoding="utf-8")
    lines = text.replace("nb_drones: 5", "nb_drones: 2").splitlines()
    return PlanValidator(Graph(MapParser().parse_lines(lines)))


def test_position_label() -> None:
    """Check the output name of a position inside a zone and in transit."""
    assert Position("roof1").label == "roof1"
    assert Position("roof1", AIR).label == "hub-roof1"
    assert Position("roof1", AIR).in_transit
    assert not Position("roof1").in_transit


def test_plan_sizes() -> None:
    """Check the number of drones and turns of a plan."""
    plan = Plan([GOOD_D1, GOOD_D2])
    assert plan.nb_drones == 2
    assert plan.nb_turns == 4
    assert plan.route_length(2) == 5
    assert Plan([]).nb_turns == 0


def test_plan_moves() -> None:
    """Check that only the drones that change position are listed."""
    plan = Plan([GOOD_D1, GOOD_D2])
    assert plan.moves(1) == [(1, Position("corridorA")),
                             (2, Position("roof1", AIR))]
    assert plan.moves(4) == [(2, Position("goal"))]


def test_invalid_plan_error_message() -> None:
    """Check the attributes and the message of InvalidPlanError."""
    error = InvalidPlanError(3, "bad move")
    assert error.turn == 3
    assert error.reason == "bad move"
    assert str(error) == "turn 3: bad move"


@pytest.mark.parametrize("name, routes", VALID_PLANS,
                         ids=[case[0] for case in VALID_PLANS])
def test_valid_plans(validator: PlanValidator, name: str,
                     routes: list[list[Position]]) -> None:
    """Check that plans following every rule are accepted."""
    validator.validate(Plan(routes))


@pytest.mark.parametrize("name, routes, turn, reason", INVALID_PLANS,
                         ids=[case[0] for case in INVALID_PLANS])
def test_invalid_plans(validator: PlanValidator, name: str,
                       routes: list[list[Position]], turn: int,
                       reason: str) -> None:
    """Check that each broken rule is reported on the right turn."""
    with pytest.raises(InvalidPlanError) as info:
        validator.validate(Plan(routes))
    assert info.value.turn == turn
    assert info.value.reason == reason
