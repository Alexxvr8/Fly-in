"""Coloured text output for the terminal."""

from fly_in.graph.graph import Graph
from fly_in.render.colors import ColorPalette
from fly_in.render.text_output import TextRenderer
from fly_in.simulation.plan import Position


class TerminalRenderer(TextRenderer):
    """Prints a plan with every move painted in its zone colour.

    Only format_move changes: the parent builds the lines and calls it
    for every move, so the colours appear without touching anything
    else.

    Attributes:
        _graph: Graph used to find the colour of each zone.
        _palette: Palette that paints the text.
    """

    def __init__(self, graph: Graph, palette: ColorPalette) -> None:
        """Create a terminal renderer.

        Args:
            graph: Graph used to find the colour of each zone.
            palette: Palette that paints the text.
        """
        self._graph = graph
        self._palette = palette

    def format_move(self, drone_id: int, position: Position) -> str:
        """Return the text of one move, painted with its zone colour.

        Args:
            drone_id: Number of the drone that moves.
            position: Where the drone is after the move. Its zone is the
                destination, also while the drone is in transit.

        Returns:
            The move text, painted when the palette is enabled and the
            zone has a known colour.
        """
        text = super().format_move(drone_id, position)
        zone = self._graph.zone(position.zone)
        color = zone.color
        return self._palette.paint(text, color)
