"""Plan model: the position of every drone at the end of every turn."""

from dataclasses import dataclass

from fly_in.models.connection import Connection


@dataclass(frozen=True)
class Position:
    """Where a drone is at the end of a turn.

    A drone is either inside a zone, or on a connection on its way to a
    restricted zone.

    Attributes:
        zone: Zone the drone is in, or is flying to when in transit.
        via: Connection the drone is flying over, or None if the drone
            is inside the zone.
    """

    zone: str
    via: Connection | None = None

    @property
    def in_transit(self) -> bool:
        """Whether the drone is on a connection toward a restricted zone."""
        return self.via is not None

    @property
    def label(self) -> str:
        """Name used in the simulation output.

        Returns:
            The connection name when in transit, the zone name otherwise.
        """
        if self.via is not None:
            return self.via.name
        return self.zone


class Plan:
    """Turn-by-turn positions of every drone.

    Turn 0 is the initial state, with every drone at the start hub.

    Attributes:
        _routes: Positions of each drone at each turn; _routes[0] holds
            the positions of drone 1.
    """

    def __init__(self, routes: list[list[Position]]) -> None:
        """Store the positions of every drone.

        Args:
            routes: One list of positions per drone, all with the same
                length (number of turns + 1).
        """
        self._routes = routes

    @property
    def nb_drones(self) -> int:
        """Number of drones in the plan."""
        return len(self._routes)

    @property
    def nb_turns(self) -> int:
        """Number of turns of the plan, without the initial turn 0."""
        if not self._routes:
            return 0
        return len(self._routes[0]) - 1

    def position(self, drone_id: int, turn: int) -> Position:
        """Return where a drone is at the end of a turn.

        Args:
            drone_id: Drone number, starting at 1.
            turn: Turn number, 0 being the initial state.

        Returns:
            The position of the drone.
        """
        return self._routes[drone_id - 1][turn]

    def route_length(self, drone_id: int) -> int:
        """Return how many positions a drone has in the plan.

        Args:
            drone_id: Drone number, starting at 1.

        Returns:
            The number of positions of the drone, turn 0 included.
        """
        return len(self._routes[drone_id - 1])

    def moves(self, turn: int) -> list[tuple[int, Position]]:
        """Return the drones that move during a turn.

        Args:
            turn: Turn number, from 1 to nb_turns.

        Returns:
            Pairs of drone number and new position, for every drone whose
            position changed since the previous turn.
        """
        result: list[tuple[int, Position]] = []
        for drone_id in range(1, self.nb_drones + 1):
            before = self.position(drone_id, turn - 1)
            after = self.position(drone_id, turn)
            if before != after:
                result.append((drone_id, after))
        return result
