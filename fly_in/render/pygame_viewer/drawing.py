"""Drawing of the map, the drones and the side panel with pygame."""

import math

import pygame

from fly_in.graph.graph import Graph
from fly_in.models.zone_type import ZoneType
from fly_in.render.colors import COLORS, RAINBOW
from fly_in.render.pygame_viewer.animation import Animator
from fly_in.render.pygame_viewer.layout import Layout

Color = tuple[int, int, int]

BACKGROUND: Color = (18, 20, 26)
GRID: Color = (28, 31, 39)
PANEL: Color = (27, 30, 38)
LINK: Color = (78, 84, 100)
TEXT: Color = (226, 228, 235)
MUTED: Color = (140, 146, 160)
DEFAULT_ZONE: Color = (120, 130, 150)
BLOCKED: Color = (70, 72, 80)
DRONE: Color = (245, 246, 250)
DELIVERED: Color = (120, 200, 140)
PRIORITY_RING: Color = (90, 160, 255)
RESTRICTED_RING: Color = (235, 90, 90)
TOOLTIP: Color = (40, 44, 56)
LABEL_MIN_RADIUS = 15


class Painter:
    """Draws one frame of the replay on a pygame surface.

    Attributes:
        _screen: The surface to draw on.
        _graph: The graph of the map.
        _layout: Screen positions of the zones.
        _blocked: Names of the blocked zones, which the graph leaves out.
        _fonts: Fonts by size, created once.
    """

    def __init__(self, screen: pygame.Surface, graph: Graph,
                 layout: Layout, blocked: list[str]) -> None:
        """Prepare the painter.

        Args:
            screen: The surface to draw on.
            graph: The graph of the map.
            layout: Screen positions of the zones.
            blocked: Names of the blocked zones.
        """
        self._screen = screen
        self._graph = graph
        self._layout = layout
        self._blocked = blocked
        self._fonts: dict[int, pygame.font.Font] = {}

    def _font(self, size: int) -> pygame.font.Font:
        """Return the default font at a size, created on first use.

        Args:
            size: Font size in pixels.

        Returns:
            The font.
        """
        if size not in self._fonts:
            self._fonts[size] = pygame.font.Font(None, size)
        return self._fonts[size]

    def _text(self, words: str, position: tuple[float, float], size: int,
              color: Color, centered: bool = False) -> None:
        """Write a line of text.

        Args:
            words: Text to write.
            position: Top-left corner, or centre when centered is True.
            size: Font size in pixels.
            color: Text colour.
            centered: Whether position is the centre of the text.
        """
        surface = self._font(size).render(words, True, color)
        rect = surface.get_rect()
        if centered:
            rect.center = (int(position[0]), int(position[1]))
        else:
            rect.topleft = (int(position[0]), int(position[1]))
        self._screen.blit(surface, rect)

    def _zone_color(self, zone: str, time: float) -> Color:
        """Return the colour of a zone from its metadata.

        Args:
            zone: Name of the zone.
            time: Moment of the replay, used to animate "rainbow".

        Returns:
            The RGB colour; a neutral grey when none is given or the
            name is unknown.
        """
        name = self._graph.zone(zone).color
        if name == "rainbow":
            index = int(time * 4) % len(RAINBOW)
            return COLORS[RAINBOW[index]]
        if name is None or name not in COLORS:
            return DEFAULT_ZONE
        return COLORS[name]

    def _dashed_circle(self, center: tuple[float, float], radius: float,
                       color: Color, width: int) -> None:
        """Draw a dashed circle.

        Args:
            center: Centre of the circle.
            radius: Radius in pixels.
            color: Line colour.
            width: Line width in pixels.
        """
        rect = pygame.Rect(0, 0, int(2 * radius), int(2 * radius))
        rect.center = (int(center[0]), int(center[1]))
        dashes = 12
        for index in range(dashes):
            start = 2 * math.pi * index / dashes
            pygame.draw.arc(self._screen, color, rect, start,
                            start + math.pi / dashes, width)

    def draw_background(self, area: pygame.Rect) -> None:
        """Fill the map area and draw a faint grid.

        Args:
            area: The map area of the window.
        """
        self._screen.fill(BACKGROUND)
        for x in range(area.left, area.right, 40):
            pygame.draw.line(self._screen, GRID, (x, area.top),
                             (x, area.bottom))
        for y in range(area.top, area.bottom, 40):
            pygame.draw.line(self._screen, GRID, (area.left, y),
                             (area.right, y))

    def draw_connections(self, used: dict[str, int]) -> None:
        """Draw every connection, thicker when its capacity is higher.

        Args:
            used: Drones using each connection during the current turn,
                indexed by connection name.
        """
        seen: set[str] = set()
        for zone in self._graph.zone_names():
            for _, connection in self._graph.neighbors(zone):
                if connection.name in seen:
                    continue
                seen.add(connection.name)
                start = self._layout.point(connection.zone_a)
                end = self._layout.point(connection.zone_b)
                width = 2 + min(connection.max_link_capacity, 4)
                pygame.draw.line(self._screen, LINK, start, end, width)
                count = used.get(connection.name, 0)
                if count or connection.max_link_capacity > 1:
                    middle = ((start[0] + end[0]) / 2,
                              (start[1] + end[1]) / 2 - 12)
                    color = TEXT if count else MUTED
                    self._text(f"{count}/{connection.max_link_capacity}",
                               middle, 16, color, centered=True)

    def draw_zones(self, occupancy: dict[str, int], time: float) -> None:
        """Draw every zone with its type, colour, name and occupancy.

        Args:
            occupancy: Drones inside each zone at the current turn.
            time: Moment of the replay.
        """
        radius = self._layout.zone_radius
        hubs = (self._graph.start, self._graph.end)
        for zone in self._graph.zone_names():
            center = self._layout.point(zone)
            color = self._zone_color(zone, time)
            zone_type = self._graph.zone(zone).zone_type
            fill = (color[0] // 3, color[1] // 3, color[2] // 3)
            pygame.draw.circle(self._screen, fill, center, radius)
            pygame.draw.circle(self._screen, color, center, radius, 2)
            if zone_type is ZoneType.PRIORITY:
                pygame.draw.circle(self._screen, PRIORITY_RING, center,
                                   radius + 5, 3)
            if zone_type is ZoneType.RESTRICTED:
                self._dashed_circle(center, radius + 6, RESTRICTED_RING, 2)
            if zone in hubs:
                pygame.draw.circle(self._screen, color, center,
                                   radius + 6, 2)

            count = occupancy.get(zone, 0)
            capacity = ("" if zone in hubs
                        else f"/{self._graph.capacity(zone)}")
            label_y = center[1] + radius + 14
            if radius >= LABEL_MIN_RADIUS or zone in hubs:
                self._text(zone, (center[0], label_y), 16, TEXT,
                           centered=True)
                self._text(f"{count}{capacity}", (center[0], label_y + 14),
                           15, TEXT if count else MUTED, centered=True)
            elif count:
                self._text(f"{count}{capacity}", (center[0], label_y - 2),
                           15, TEXT, centered=True)

    def draw_blocked(self) -> None:
        """Draw blocked zones, which are not part of the graph."""
        radius = self._layout.zone_radius
        for zone in self._blocked:
            x, y = self._layout.point(zone)
            pygame.draw.circle(self._screen, BLOCKED, (x, y), radius)
            offset = radius * 0.6
            pygame.draw.line(self._screen, BACKGROUND, (x - offset,
                             y - offset), (x + offset, y + offset), 3)
            pygame.draw.line(self._screen, BACKGROUND, (x - offset,
                             y + offset), (x + offset, y - offset), 3)
            if radius >= LABEL_MIN_RADIUS:
                self._text(zone, (x, y + radius + 14), 16, MUTED,
                           centered=True)

    def draw_drones(self, animator: Animator, nb_drones: int, time: float,
                    delivered: set[int]) -> None:
        """Draw every drone at its current place.

        Args:
            animator: Gives the position of each drone in time.
            nb_drones: Number of drones.
            time: Moment of the replay.
            delivered: Drones already at the end hub.
        """
        radius = max(7.0, self._layout.zone_radius * 0.42)
        for drone_id in range(1, nb_drones + 1):
            center = animator.drone_point(drone_id, time)
            color = DELIVERED if drone_id in delivered else DRONE
            pygame.draw.circle(self._screen, color, center, radius)
            pygame.draw.circle(self._screen, BACKGROUND, center, radius, 1)
            if radius >= 8:
                self._text(str(drone_id), center, int(radius * 1.5),
                           BACKGROUND, centered=True)

    def draw_tooltip(self, zone: str, mouse: tuple[int, int],
                     occupancy: dict[str, int]) -> None:
        """Draw a box with the details of the zone under the mouse.

        Args:
            zone: Name of the zone under the mouse.
            mouse: Pixel position of the mouse.
            occupancy: Drones inside each zone at the current turn.
        """
        details = self._graph.zone(zone)
        hubs = (self._graph.start, self._graph.end)
        capacity = ("no limit" if zone in hubs
                    else str(self._graph.capacity(zone)))
        lines = [zone, f"type: {details.zone_type.value}",
                 f"color: {details.color or 'none'}",
                 f"drones: {occupancy.get(zone, 0)} / {capacity}"]
        width = max(self._font(16).size(line)[0] for line in lines) + 20
        box = pygame.Rect(mouse[0] + 14, mouse[1] + 14, width,
                          18 * len(lines) + 12)
        box.right = min(box.right, self._screen.get_width() - 4)
        pygame.draw.rect(self._screen, TOOLTIP, box, border_radius=6)
        pygame.draw.rect(self._screen, LINK, box, 1, border_radius=6)
        for index, line in enumerate(lines):
            self._text(line, (box.left + 10, box.top + 8 + 18 * index), 16,
                       TEXT if index == 0 else MUTED)

    def draw_panel(self, area: pygame.Rect, title: str, turn: int,
                   nb_turns: int, delivered: int, nb_drones: int,
                   moves: list[str], status: str) -> None:
        """Draw the side panel with the progress and the controls.

        Args:
            area: The panel area of the window.
            title: Name of the map.
            turn: Turn being shown.
            nb_turns: Number of turns of the plan.
            delivered: Number of drones at the end hub.
            nb_drones: Number of drones.
            moves: Moves of the current turn, in output format.
            status: Playback status, e.g. "playing x1".
        """
        pygame.draw.rect(self._screen, PANEL, area)
        x = area.left + 20
        self._text("Fly-in", (x, 22), 34, TEXT)
        self._text(title, (x, 54), 18, MUTED)

        self._text("Turn", (x, 92), 18, MUTED)
        self._text(f"{turn} / {nb_turns}", (x, 110), 40, TEXT)
        self._text("Delivered", (x, 158), 18, MUTED)
        bar = pygame.Rect(x, 178, area.width - 40, 10)
        pygame.draw.rect(self._screen, GRID, bar, border_radius=5)
        if nb_drones:
            done = bar.copy()
            done.width = int(bar.width * delivered / nb_drones)
            pygame.draw.rect(self._screen, DELIVERED, done, border_radius=5)
        self._text(f"{delivered} / {nb_drones}", (x, 194), 18, TEXT)

        self._text("Moves this turn", (x, 232), 18, MUTED)
        line_y = 252
        line = ""
        for move in moves:
            candidate = f"{line} {move}".strip()
            if self._font(16).size(candidate)[0] > area.width - 40 and line:
                self._text(line, (x, line_y), 16, TEXT)
                line_y += 18
                line = move
            else:
                line = candidate
            if line_y > 470:
                break
        if line and line_y <= 470:
            self._text(line, (x, line_y), 16, TEXT)

        self._draw_legend(x, 500)
        self._text(status, (x, area.bottom - 104), 18, TEXT)
        controls = ["space  play / pause", "left / right  step",
                    "up / down  speed", "r  restart   q  quit"]
        for index, words in enumerate(controls):
            self._text(words, (x, area.bottom - 82 + 18 * index), 16, MUTED)

    def _draw_legend(self, x: int, y: int) -> None:
        """Draw the legend of the zone types.

        Args:
            x: Left edge of the legend.
            y: Top edge of the legend.
        """
        self._text("Legend", (x, y), 18, MUTED)
        center_x = x + 10
        pygame.draw.circle(self._screen, DEFAULT_ZONE, (center_x, y + 32),
                           7, 2)
        pygame.draw.circle(self._screen, PRIORITY_RING, (center_x, y + 32),
                           10, 2)
        self._text("priority zone", (x + 26, y + 25), 16, TEXT)
        pygame.draw.circle(self._screen, DEFAULT_ZONE, (center_x, y + 58),
                           7, 2)
        self._dashed_circle((center_x, y + 58), 10, RESTRICTED_RING, 2)
        self._text("restricted zone (2 turns)", (x + 26, y + 51), 16, TEXT)
        pygame.draw.circle(self._screen, BLOCKED, (center_x, y + 84), 8)
        self._text("blocked zone", (x + 26, y + 77), 16, TEXT)
        pygame.draw.circle(self._screen, DRONE, (center_x, y + 110), 7)
        self._text("drone   n/c  drones / capacity", (x + 26, y + 103), 16,
                   TEXT)
