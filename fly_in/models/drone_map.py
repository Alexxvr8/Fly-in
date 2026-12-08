"""..."""

from dataclasses import dataclass

from fly_in.models.connection import Connection
from fly_in.models.zone import Zone


@dataclass(frozen=True)
class DroneMap:
    nb_drones: int
    zones: dict[str, Zone]
    connections: list[Connection]
    start_name: str
    end_name: str

    @property
    def start(self) -> Zone:
        return self.zones[self.start_name]

    @property
    def end(self) -> Zone:
        return self.zones[self.end_name]
