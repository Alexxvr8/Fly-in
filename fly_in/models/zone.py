"""Zone model: a node of the drone network."""

from dataclasses import dataclass

from fly_in.models.zone_type import ZoneType


@dataclass(frozen=True)
class Zone:
    """A zone of the map, as defined by a hub line.

    Attributes:
        name: Unique name of the zone.
        x: Horizontal coordinate.
        y: Vertical coordinate.
        zone_type: Type of the zone (movement cost and access).
        color: Optional display color.
        max_drones: Maximum number of drones in the zone at the same time.
    """
    name: str
    x: int
    y: int
    zone_type: ZoneType = ZoneType.NORMAL
    color: str | None = None
    max_drones: int = 1
