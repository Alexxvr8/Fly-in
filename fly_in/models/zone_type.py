"""Zone types and the movement rules attached to them."""

from enum import Enum


class ZoneType(Enum):
    """Type of a zone, which defines its movement cost and access."""
    NORMAL = "normal"
    BLOCKED = "blocked"
    RESTRICTED = "restricted"
    PRIORITY = "priority"

    @property
    def move_cost(self) -> int:
        """Number of turns needed to enter a zone of this type.

        Returns:
            2 for restricted zones, 1 for every other type.
        """
        if self is ZoneType.RESTRICTED:
            return 2
        return 1

    @property
    def is_accessible(self) -> bool:
        """Whether drones are allowed to enter a zone of this type.

        Returns:
            False for blocked zones, True otherwise.
        """
        if self is ZoneType.BLOCKED:
            return False
        return True
