"""Tests of the text output, the colour palette and the terminal."""

import io
import sys

import pytest

from fly_in.graph.graph import Graph
from fly_in.models.connection import Connection
from fly_in.parsing.map_parser import MapParser
from fly_in.render.colors import RESET, ColorPalette
from fly_in.render.terminal import TerminalRenderer
from fly_in.render.text_output import TextRenderer
from fly_in.simulation.plan import Plan, Position

RED = "\033[38;2;230;57;70m"
MAP_LINES: list[str] = [
    "nb_drones: 2",
    "start_hub: start 0 0",
    "hub: roof 1 0 [color=red zone=restricted]",
    "hub: plain 1 1 [max_drones=2]",
    "end_hub: goal 2 0 [color=rainbow]",
    "connection: start-roof",
    "connection: start-plain",
    "connection: roof-goal",
    "connection: plain-goal",
]


@pytest.fixture
def graph(parser: MapParser) -> Graph:
    """Provide a graph with a red zone, a plain zone and a rainbow end.

    Args:
        parser: Fresh map parser.

    Returns:
        The graph of MAP_LINES.
    """
    return Graph(parser.parse_lines(MAP_LINES))


@pytest.fixture
def plan() -> Plan:
    """Provide a two-drone plan with a turn in transit.

    Returns:
        A plan of 3 turns over MAP_LINES.
    """
    link = Connection("start", "roof")
    return Plan([
        [Position("start"), Position("roof", link), Position("roof"),
         Position("goal")],
        [Position("start"), Position("plain"), Position("goal"),
         Position("goal")],
    ])


def test_text_lines(plan: Plan) -> None:
    """Every turn gives one line, in drone order, without arrivals."""
    assert TextRenderer().lines(plan) == [
        "D1-start-roof D2-plain",
        "D1-roof D2-goal",
        "D1-goal",
    ]


def test_text_render_prints(plan: Plan,
                            capsys: pytest.CaptureFixture[str]) -> None:
    """render prints the same lines that lines returns."""
    TextRenderer().render(plan)
    output = capsys.readouterr().out
    assert output.splitlines() == TextRenderer().lines(plan)


@pytest.mark.parametrize("color", ["red", "rainbow", "unknown", None])
def test_paint_disabled(color: str | None) -> None:
    """A disabled palette never changes the text."""
    assert ColorPalette(False).paint("D1-roof", color) == "D1-roof"


def test_paint_known_color() -> None:
    """A known colour wraps the text in its code and the reset code."""
    assert ColorPalette(True).paint("D1", "red") == RED + "D1" + RESET


@pytest.mark.parametrize("color", ["unknown", None])
def test_paint_without_color(color: str | None) -> None:
    """Unknown or missing colours leave the text unchanged."""
    assert ColorPalette(True).paint("D1", color) == "D1"


def test_paint_rainbow() -> None:
    """Rainbow paints each letter and ends with one reset code."""
    painted = ColorPalette(True).paint("abc", "rainbow")
    assert painted.count("\033[38;2;") == 3
    assert painted.endswith(RESET)
    assert painted.count(RESET) == 1


def test_no_color_when_not_a_terminal(
        monkeypatch: pytest.MonkeyPatch) -> None:
    """Colours are off when the output goes to a file or a pipe."""
    monkeypatch.setattr(sys, "stdout", io.StringIO())
    assert not ColorPalette.should_use_color(True)
    assert not ColorPalette.should_use_color(False)


def test_terminal_uses_destination_color(graph: Graph, plan: Plan) -> None:
    """A drone in transit is painted with the colour of its target."""
    lines = TerminalRenderer(graph, ColorPalette(True)).lines(plan)
    assert lines[0] == RED + "D1-start-roof" + RESET + " D2-plain"


def test_terminal_without_palette(graph: Graph, plan: Plan) -> None:
    """With a disabled palette the terminal output is the plain text."""
    renderer = TerminalRenderer(graph, ColorPalette(False))
    assert renderer.lines(plan) == TextRenderer().lines(plan)
