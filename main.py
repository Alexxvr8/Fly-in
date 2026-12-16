#!/usr/bin/env python3
"""Command-line entry point for the Fly-in drone routing simulator."""

import argparse
import os
import sys

from fly_in.errors import FlyInError
from fly_in.graph.graph import Graph
from fly_in.parsing.map_parser import MapParser
from fly_in.planning.planner import Planner
from fly_in.render.colors import ColorPalette
from fly_in.render.terminal import TerminalRenderer
from fly_in.simulation.validator import PlanValidator


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser.

    Returns:
        A parser that accepts the path to the map file and the
        --visual and --no-color flags.
    """
    parser = argparse.ArgumentParser(
        description="Route a fleet of drones from the start hub to the end hub"
        " in the minimum number of turns."
    )

    parser.add_argument(
        "map_file",
        help="path to the map file to simulate"
    )

    parser.add_argument(
        "--visual",
        action="store_true",
        help="open the graphical viewer after the simulation"
    )

    parser.add_argument(
        "--no-color",
        action="store_true",
        help="disable colored terminal output"
    )

    return parser


def main() -> None:
    """Read the command-line arguments, parse the map and run.

    On failure, prints an error message to stderr and exits with
    status 1.
    """
    args = build_parser().parse_args()
    map_path: str = args.map_file
    visual: bool = args.visual
    use_color: bool = not args.no_color

    try:
        drone_map = MapParser().parse_file(map_path)
        graph = Graph(drone_map)
        plan = Planner(graph).plan()
        PlanValidator(graph).validate(plan)
        palette = ColorPalette(ColorPalette.should_use_color(use_color))
        TerminalRenderer(graph, palette).render(plan)
        if visual:
            try:
                from fly_in.render.pygame_viewer.viewer import PygameViewer
            except ImportError as error:
                raise FlyInError(
                    "pygame is not installed, run 'make install' and"
                    " use the virtual environment"
                ) from error
            PygameViewer(graph, drone_map,
                         os.path.basename(map_path)).render(plan)
    except FlyInError as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
