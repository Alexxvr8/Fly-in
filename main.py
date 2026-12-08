#!/usr/bin/env python3
"""..."""

import argparse
import sys


def build_parser() -> argparse.ArgumentParser:
    """   """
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
    args = build_parser().parse_args()
    map_path: str = args.map_file
    visual: bool = args.visual
    use_color: bool = not args.no_color

    try:
        print(f"map {map_path} \n")
        print(f"visual {visual} \n")
        print(f"color {use_color} \n")
    except OSError as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
