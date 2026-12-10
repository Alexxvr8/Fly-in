"""Occupancy counters of zones and connections during one turn."""

from fly_in.models.connection import Connection


class Occupancy:
    """Number of drones in each zone and on each connection in a turn.

    It only counts; comparing the counts with the capacities is the job
    of the validator.

    Attributes:
        _zones: Drones inside each zone at the end of the turn.
        _links: Drones using each connection during the turn.
    """

    def __init__(self) -> None:
        """Create empty counters."""
        self._zones: dict[str, int] = {}
        self._links: dict[Connection, int] = {}

    def add_zone(self, name: str) -> None:
        """Count one more drone inside a zone.

        Args:
            name: Name of the zone the drone ends the turn in.
        """
        self._zones[name] = self._zones.get(name, 0) + 1

    def add_link(self, connection: Connection) -> None:
        """Count one more drone using a connection.

        Args:
            connection: Connection the drone crosses or flies over.
        """
        self._links[connection] = self._links.get(connection, 0) + 1

    @property
    def zone_counts(self) -> dict[str, int]:
        """Drones inside each zone, indexed by zone name."""
        return self._zones

    @property
    def link_counts(self) -> dict[Connection, int]:
        """Drones using each connection, indexed by connection."""
        return self._links
