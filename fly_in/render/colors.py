"""ANSI colours for the terminal output, named as in the map files."""

import sys

COLORS: dict[str, tuple[int, int, int]] = {
    "red": (230, 57, 70),
    "darkred": (180, 30, 30),
    "crimson": (220, 20, 60),
    "maroon": (150, 40, 50),
    "orange": (255, 149, 0),
    "gold": (255, 215, 0),
    "yellow": (241, 196, 15),
    "lime": (50, 205, 50),
    "green": (46, 204, 113),
    "cyan": (0, 200, 220),
    "blue": (80, 140, 255),
    "purple": (155, 89, 182),
    "violet": (200, 130, 240),
    "magenta": (255, 0, 255),
    "pink": (255, 105, 180),
    "brown": (170, 110, 60),
    "gray": (150, 150, 150),
    "grey": (150, 150, 150),
    "black": (110, 110, 110),
    "white": (240, 240, 240),
}
RAINBOW: list[str] = ["red", "orange", "yellow", "green", "cyan", "blue",
                      "violet"]
RESET = "\033[0m"


class ColorPalette:
    """Paints text with the colour names used in the map files.

    Colours are written as 24-bit ANSI escape codes. Unknown colour
    names are left unpainted instead of failing, and "rainbow" paints
    every letter with the next colour of RAINBOW.

    Attributes:
        _enabled: Whether text is painted at all.
    """

    def __init__(self, enabled: bool) -> None:
        """Create a palette.

        Args:
            enabled: Whether text is painted at all.
        """
        self._enabled = enabled

    @staticmethod
    def should_use_color(requested: bool) -> bool:
        """Decide whether the output should be coloured.

        Args:
            requested: False when the user passed --no-color.

        Returns:
            True only if colours were requested and the standard output
            is a terminal, so that a file or a pipe gets plain text.
        """
        return requested and sys.stdout.isatty()

    def _ansi(self, color: str) -> str:
        """Return the escape code that starts a colour.

        Args:
            color: A colour name present in COLORS.

        Returns:
            The 24-bit ANSI code for that colour.
        """
        red, green, blue = COLORS[color]
        return f"\033[38;2;{red};{green};{blue}m"

    def _rainbow(self, text: str) -> str:
        """Paint each letter of a text with the next rainbow colour.

        Args:
            text: Text to paint.

        Returns:
            The painted text, followed by the reset code.
        """
        result = ""
        for index, letter in enumerate(text):
            color = RAINBOW[index % len(RAINBOW)]
            result += self._ansi(color) + letter
        return result + RESET

    def paint(self, text: str, color: str | None) -> str:
        """Paint a text with a colour from the map.

        Args:
            text: Text to paint.
            color: Colour name from the zone metadata, or None.

        Returns:
            The painted text, or the text unchanged when painting is
            disabled, no colour is given or the name is unknown.
        """
        if not self._enabled or color is None:
            return text
        if color == "rainbow":
            return self._rainbow(text)
        if color not in COLORS:
            return text
        return self._ansi(color) + text + RESET
