"""Connection model: a bidirectional link between two zones."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Connection:
    """A bidirectional link between two zones.

    Attributes:
        zone_a: Name of the first zone, as written in the map.
        zone_b: Name of the second zone, as written in the map.
        max_link_capacity: Maximum number of drones crossing the link
            at the same time.
    """
    zone_a: str
    zone_b: str
    max_link_capacity: int = 1

    @property
    def key(self) -> frozenset[str]:
        """Order-independent identifier of the connection.

        Returns:
            The two zone names as a frozenset, so a-b and b-a are equal.
        """
        return frozenset({self.zone_a, self.zone_b})

    @property
    def name(self) -> str:
        """Name of the connection as used in the simulation output.

        Returns:
            The two zone names joined by a dash, in their original order.
        """
        return f"{self.zone_a}-{self.zone_b}"

    def other_end(self, zone_name: str) -> str:
        """Return the zone at the opposite end of the connection.

        Args:
            zone_name: Name of one end of the connection.

        Returns:
            Name of the other end.

        Raises:
            ValueError: If zone_name is not an end of this connection.
        """
        if zone_name == self.zone_a:
            return self.zone_b
        if zone_name == self.zone_b:
            return self.zone_a
        raise ValueError(f"'{zone_name}' is not an end of {self.name}")
