"""DroneMap model: the whole parsed map."""

from dataclasses import dataclass

from fly_in.models.connection import Connection
from fly_in.models.zone import Zone


@dataclass(frozen=True)
class DroneMap:
    """Complete description of a map, as read from the input file.

    Attributes:
        nb_drones: Number of drones to route.
        zones: Every zone of the map, indexed by name.
        connections: Every connection, in file order.
        start_name: Name of the start hub.
        end_name: Name of the end hub.
    """
    nb_drones: int
    zones: dict[str, Zone]
    connections: list[Connection]
    start_name: str
    end_name: str

    @property
    def start(self) -> Zone:
        """Start hub zone.

        Returns:
            The zone where every drone begins.
        """
        return self.zones[self.start_name]

    @property
    def end(self) -> Zone:
        """End hub zone.

        Returns:
            The zone where drones are delivered.
        """
        return self.zones[self.end_name]
