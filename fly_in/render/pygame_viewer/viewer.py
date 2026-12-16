"""Interactive pygame window that replays a plan on the map."""

import math

import pygame

from fly_in.errors import FlyInError
from fly_in.graph.graph import Graph
from fly_in.models.drone_map import DroneMap
from fly_in.render.base import Renderer
from fly_in.render.pygame_viewer.animation import Animator
from fly_in.render.pygame_viewer.drawing import Painter
from fly_in.render.pygame_viewer.layout import Layout
from fly_in.simulation.plan import Plan

WINDOW_SIZE = (1280, 800)
PANEL_WIDTH = 320
FPS = 60
MIN_SPEED = 0.25
MAX_SPEED = 8.0


class PygameViewer(Renderer):
    """Replays a plan in a window, turn by turn, with smooth moves.

    The replay starts paused at turn 0. Space plays or pauses, the
    arrow keys step through turns and change the speed, R restarts and
    Q, Escape or closing the window quits. Hovering a zone shows its
    details.

    Attributes:
        _graph: The graph of the map.
        _drone_map: The parsed map, for the blocked zones and the
            coordinates of every zone.
        _title: Name shown in the side panel.
        _time: Moment of the replay; 2.5 is halfway through turn 3.
        _speed: Turns played per second.
        _playing: Whether the replay is running.
        _mouse: Last known pixel position of the mouse.
        _hovered: Zone under the mouse, shown in a tooltip, or None.
    """

    def __init__(self, graph: Graph, drone_map: DroneMap,
                 title: str) -> None:
        """Prepare the viewer.

        Args:
            graph: The graph of the map.
            drone_map: The parsed map.
            title: Name shown in the side panel, e.g. the map file name.
        """
        self._graph = graph
        self._drone_map = drone_map
        self._title = title
        self._time = 0.0
        self._speed = 1.0
        self._playing = False
        self._mouse = (0, 0)
        self._hovered: str | None = None

    def _current_turn(self, nb_turns: int) -> int:
        """Return the turn being shown.

        Args:
            nb_turns: Number of turns of the plan.

        Returns:
            The turn whose moves are on screen: the next whole turn
            while a move is animated.
        """
        return min(nb_turns, math.ceil(self._time))

    def _handle_key(self, key: int, nb_turns: int) -> bool:
        """Apply a key press to the replay.

        Args:
            key: The pygame key code.
            nb_turns: Number of turns of the plan.

        Returns:
            False if the key asks to quit, True otherwise.
        """
        if key in (pygame.K_q, pygame.K_ESCAPE):
            return False
        if key == pygame.K_SPACE:
            if self._time >= nb_turns:
                self._time = 0.0
            self._playing = not self._playing
        elif key == pygame.K_RIGHT:
            self._playing = False
            self._time = min(float(nb_turns), math.floor(self._time) + 1.0)
        elif key == pygame.K_LEFT:
            self._playing = False
            self._time = max(0.0, math.ceil(self._time) - 1.0)
        elif key == pygame.K_UP:
            self._speed = min(MAX_SPEED, self._speed * 2)
        elif key == pygame.K_DOWN:
            self._speed = max(MIN_SPEED, self._speed / 2)
        elif key == pygame.K_r:
            self._time = 0.0
            self._playing = True
        return True

    def _occupancy(self, plan: Plan,
                   turn: int) -> tuple[dict[str, int], dict[str, int]]:
        """Count the drones in each zone and on each connection.

        Args:
            plan: The plan being replayed.
            turn: Turn to count.

        Returns:
            Drones inside each zone at the end of the turn, and drones
            using each connection during the turn, both by name.
        """
        zones: dict[str, int] = {}
        links: dict[str, int] = {}
        for drone_id in range(1, plan.nb_drones + 1):
            after = plan.position(drone_id, turn)
            if after.via is not None:
                links[after.via.name] = links.get(after.via.name, 0) + 1
                continue
            zones[after.zone] = zones.get(after.zone, 0) + 1
            if turn == 0:
                continue
            before = plan.position(drone_id, turn - 1)
            if before.via is None and before.zone != after.zone:
                for neighbor, connection in self._graph.neighbors(
                        before.zone):
                    if neighbor == after.zone:
                        links[connection.name] = (
                            links.get(connection.name, 0) + 1)
        return zones, links

    def _draw_frame(self, painter: Painter, animator: Animator, plan: Plan,
                    areas: tuple[pygame.Rect, pygame.Rect]) -> None:
        """Draw the whole window for the current moment.

        Args:
            painter: Draws the parts of the frame.
            animator: Gives the position of each drone in time.
            plan: The plan being replayed.
            areas: The map area and the panel area of the window.
        """
        map_area, panel_area = areas
        turn = self._current_turn(plan.nb_turns)
        zones, links = self._occupancy(plan, turn)
        delivered = {drone_id for drone_id in range(1, plan.nb_drones + 1)
                     if plan.position(drone_id, turn).label
                     == self._graph.end}
        moves = [f"D{drone_id}-{position.label}"
                 for drone_id, position in plan.moves(turn)] if turn else []
        if self._time >= plan.nb_turns:
            status = "finished - space to replay"
        elif self._playing:
            status = f"playing x{self._speed:g}"
        else:
            status = f"paused x{self._speed:g}"

        painter.draw_background(map_area)
        painter.draw_connections(links)
        painter.draw_blocked()
        painter.draw_zones(zones, self._time)
        painter.draw_drones(animator, plan.nb_drones, self._time,
                            delivered)
        painter.draw_panel(panel_area, self._title, turn, plan.nb_turns,
                           len(delivered), plan.nb_drones, moves, status)
        if self._hovered is not None:
            painter.draw_tooltip(self._hovered, self._mouse, zones)

    def render(self, plan: Plan) -> None:
        """Open the window and replay the plan until the user quits.

        Args:
            plan: The plan to replay.

        Raises:
            FlyInError: If the window cannot be opened, e.g. when no
                display is available.
        """
        try:
            pygame.display.init()
            if pygame.display.get_driver() == "offscreen":
                raise pygame.error("no display available")
            pygame.font.init()
            screen = pygame.display.set_mode(WINDOW_SIZE)
        except pygame.error as error:
            pygame.quit()
            raise FlyInError(
                f"cannot open the graphical viewer: {error}") from None
        pygame.display.set_caption(f"Fly-in - {self._title}")

        width, height = WINDOW_SIZE
        map_area = pygame.Rect(0, 0, width - PANEL_WIDTH, height)
        panel_area = pygame.Rect(width - PANEL_WIDTH, 0, PANEL_WIDTH, height)
        layout = Layout(list(self._drone_map.zones.values()),
                        (map_area.x, map_area.y, map_area.width,
                         map_area.height))
        blocked = [name for name in self._drone_map.zones
                   if name not in self._graph.zone_names()]
        painter = Painter(screen, self._graph, layout, blocked)
        animator = Animator(plan, layout)
        clock = pygame.time.Clock()

        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    running = self._handle_key(event.key, plan.nb_turns)
                elif event.type == pygame.MOUSEMOTION:
                    self._mouse = event.pos
                    self._hovered = layout.zone_at(event.pos)
            elapsed = clock.tick(FPS) / 1000
            if self._playing:
                self._time = min(float(plan.nb_turns),
                                 self._time + elapsed * self._speed)
                if self._time >= plan.nb_turns:
                    self._playing = False
            self._draw_frame(painter, animator, plan,
                             (map_area, panel_area))
            pygame.display.flip()
        pygame.quit()
