"""..."""

from dataclasses import dataclass

from fly_in.models.zone_type import ZoneType


@dataclass(frozen=True)
class Zone:
    name: str
    x: int
    y: int
    zone_type: ZoneType = ZoneType.NORMAL
    color: str | None = None
    max_drones: int = 1
