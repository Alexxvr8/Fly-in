"""Smooth drone positions between two turns of a plan."""

import math

from fly_in.render.pygame_viewer.layout import Layout
from fly_in.simulation.plan import Plan, Position

SLOTS_PER_RING = 8


class Animator:
    """Computes where each drone is drawn at any moment of the replay.

    Time is a real number: 2.0 is the end of turn 2 and 2.5 is halfway
    through turn 3. Between two turns a drone glides from its old place
    to its new one. A drone flying to a restricted zone is drawn in the
    middle of the connection. Drones sharing a zone are spread on small
    rings around its centre so that they do not hide each other.

    Attributes:
        _plan: The plan being replayed.
        _layout: Screen positions of the zones.
        _slots: For each (drone, turn), its place among the drones
            sharing the same spot and how many drones share it.
    """

    def __init__(self, plan: Plan, layout: Layout) -> None:
        """Prepare the replay of a plan.

        Args:
            plan: The plan to replay.
            layout: Screen positions of the zones.
        """
        self._plan = plan
        self._layout = layout
        self._slots: dict[tuple[int, int], tuple[int, int]] = {}
        for turn in range(plan.nb_turns + 1):
            groups: dict[str, list[int]] = {}
            for drone_id in range(1, plan.nb_drones + 1):
                label = plan.position(drone_id, turn).label
                groups.setdefault(label, []).append(drone_id)
            for drones in groups.values():
                for slot, drone_id in enumerate(drones):
                    self._slots[(drone_id, turn)] = (slot, len(drones))

    @staticmethod
    def _ease(progress: float) -> float:
        """Smooth a linear progress so moves start and stop gently.

        Args:
            progress: Linear progress between 0 and 1.

        Returns:
            The eased progress, also between 0 and 1.
        """
        return progress * progress * (3 - 2 * progress)

    def _spread(self, slot: int, count: int) -> tuple[float, float]:
        """Return the offset of a drone among drones on the same spot.

        Args:
            slot: Index of the drone in its group.
            count: Number of drones in the group.

        Returns:
            The (dx, dy) offset in pixels from the centre of the spot.
        """
        if count <= 1:
            return 0.0, 0.0
        ring = slot // SLOTS_PER_RING
        in_ring = min(SLOTS_PER_RING, count - ring * SLOTS_PER_RING)
        angle = 2 * math.pi * (slot % SLOTS_PER_RING) / in_ring
        distance = self._layout.zone_radius * (0.55 + 0.45 * ring)
        return distance * math.cos(angle), distance * math.sin(angle)

    def _base_point(self, position: Position) -> tuple[float, float]:
        """Return the centre of the spot a position stands for.

        Args:
            position: A drone position.

        Returns:
            The centre of its zone, or the middle of the connection for
            a drone in transit.
        """
        target_x, target_y = self._layout.point(position.zone)
        if position.via is None:
            return target_x, target_y
        source_x, source_y = self._layout.point(
            position.via.other_end(position.zone))
        return (source_x + target_x) / 2, (source_y + target_y) / 2

    def _point_at_turn(self, drone_id: int,
                       turn: int) -> tuple[float, float]:
        """Return where a drone is drawn at the end of a turn.

        Args:
            drone_id: Drone number, starting at 1.
            turn: Turn number.

        Returns:
            The (x, y) pixel position of the drone.
        """
        base_x, base_y = self._base_point(self._plan.position(drone_id,
                                                              turn))
        slot, count = self._slots[(drone_id, turn)]
        dx, dy = self._spread(slot, count)
        return base_x + dx, base_y + dy

    def drone_point(self, drone_id: int,
                    time: float) -> tuple[float, float]:
        """Return where a drone is drawn at a moment of the replay.

        Args:
            drone_id: Drone number, starting at 1.
            time: Moment of the replay, between 0 and the number of
                turns.

        Returns:
            The (x, y) pixel position of the drone.
        """
        time = max(0.0, min(time, float(self._plan.nb_turns)))
        turn = min(int(time), self._plan.nb_turns - 1)
        if self._plan.nb_turns == 0:
            return self._point_at_turn(drone_id, 0)
        progress = self._ease(time - turn)
        start_x, start_y = self._point_at_turn(drone_id, turn)
        end_x, end_y = self._point_at_turn(drone_id, turn + 1)
        return (start_x + (end_x - start_x) * progress,
                start_y + (end_y - start_y) * progress)
