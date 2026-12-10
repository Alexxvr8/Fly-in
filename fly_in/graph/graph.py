"""Graph view of a map: adjacency, movement costs and capacities."""

from fly_in.models.connection import Connection
from fly_in.models.drone_map import DroneMap
from fly_in.models.zone import Zone
from fly_in.models.zone_type import ZoneType


class Graph:
    """Map reorganised as a graph for fast pathfinding queries.

    Blocked zones are left out, except the start and end hubs, which are
    always usable.

    Attributes:
        _map: The parsed map the graph is built from.
        _adjacency: Usable neighbors of each usable zone, with the
            connection that leads to each of them.
    """

    def __init__(self, drone_map: DroneMap) -> None:
        """Build the adjacency list from the map.

        Args:
            drone_map: The parsed map.
        """
        self._map: DroneMap = drone_map
        self._adjacency: dict[str, list[tuple[str, Connection]]] = {}
        for name in drone_map.zones:
            if self._is_usable(name):
                self._adjacency[name] = []
        for connection in drone_map.connections:
            zone_a = connection.zone_a
            zone_b = connection.zone_b
            if self._is_usable(zone_a) and self._is_usable(zone_b):
                self._adjacency[zone_a].append((zone_b, connection))
                self._adjacency[zone_b].append((zone_a, connection))

    def _is_usable(self, name: str) -> bool:
        """Whether a zone can be used by the drones.

        Args:
            name: Name of the zone.

        Returns:
            True for the start and end hubs and for every zone that is
            not blocked.
        """
        if name in (self.start, self.end):
            return True
        return self._map.zones[name].zone_type.is_accessible

    @property
    def start(self) -> str:
        """Name of the start hub."""
        return self._map.start_name

    @property
    def end(self) -> str:
        """Name of the end hub."""
        return self._map.end_name

    @property
    def nb_drones(self) -> int:
        """Number of drones to route."""
        return self._map.nb_drones

    def zone_names(self) -> list[str]:
        """Return the names of every usable zone.

        Returns:
            The usable zone names, blocked zones excluded.
        """
        return list(self._adjacency.keys())

    def zone(self, name: str) -> Zone:
        """Return the full zone object.

        Args:
            name: Name of the zone.

        Returns:
            The zone with that name.
        """
        return self._map.zones[name]

    def neighbors(self, name: str) -> list[tuple[str, Connection]]:
        """Return the zones reachable in one move.

        Args:
            name: Name of a usable zone.

        Returns:
            Pairs of neighbor name and the connection that leads to it.
        """
        return self._adjacency[name]

    def entry_cost(self, name: str) -> int:
        """Return the number of turns needed to enter a zone.

        Args:
            name: Name of the destination zone.

        Returns:
            2 for restricted zones, 1 otherwise.
        """
        return self._map.zones[name].zone_type.move_cost

    def capacity(self, name: str) -> int:
        """Return how many drones can be in a zone at the same time.

        Args:
            name: Name of the zone.

        Returns:
            nb_drones for the start and end hubs, which have no limit,
            and max_drones for any other zone.
        """
        if name in (self.start, self.end):
            return self._map.nb_drones
        return self._map.zones[name].max_drones

    def is_priority(self, name: str) -> bool:
        """Whether a zone is a priority zone.

        Args:
            name: Name of the zone.

        Returns:
            True if the zone type is priority.
        """
        return self._map.zones[name].zone_type is ZoneType.PRIORITY
