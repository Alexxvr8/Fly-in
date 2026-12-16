"""Conversion from map coordinates to screen pixels."""

import math

from fly_in.models.zone import Zone

MARGIN = 70
MIN_ZONE_RADIUS = 9.0
MAX_ZONE_RADIUS = 26.0
MAX_STRETCH = 2.5


class Layout:
    """Places every zone of the map inside a rectangle of the screen.

    Map coordinates are scaled to fill the drawing area. One axis may be
    stretched up to MAX_STRETCH times more than the other, so that long
    and flat maps still use the height of the window. The y axis points
    up, as on a math plot, so a zone with a larger y is drawn higher.

    Attributes:
        _points: Screen position of each zone, indexed by name.
        _zone_radius: Radius used to draw every zone, in pixels.
    """

    def __init__(self, zones: list[Zone],
                 area: tuple[int, int, int, int]) -> None:
        """Compute the screen position of every zone.

        Args:
            zones: Every zone of the map, blocked ones included.
            area: Drawing rectangle as (x, y, width, height) in pixels.
        """
        area_x, area_y, width, height = area
        names = [zone.name for zone in zones]
        xs = [zone.x for zone in zones]
        ys = [zone.y for zone in zones]
        min_x, min_y = min(xs), min(ys)
        span_x = max(max(xs) - min_x, 1)
        span_y = max(max(ys) - min_y, 1)

        usable_w = width - 2 * MARGIN
        usable_h = height - 2 * MARGIN
        scale_x = usable_w / span_x
        scale_y = usable_h / span_y
        scale_x = min(scale_x, scale_y * MAX_STRETCH)
        scale_y = min(scale_y, scale_x * MAX_STRETCH)
        offset_x = (usable_w - span_x * scale_x) / 2
        offset_y = (usable_h - span_y * scale_y) / 2

        self._points: dict[str, tuple[float, float]] = {}
        for name, x, y in zip(names, xs, ys):
            screen_x = area_x + MARGIN + offset_x + (x - min_x) * scale_x
            screen_y = (area_y + height - MARGIN - offset_y
                        - (y - min_y) * scale_y)
            self._points[name] = (screen_x, screen_y)
        self._zone_radius = self._radius_for(list(self._points.values()))

    @staticmethod
    def _radius_for(points: list[tuple[float, float]]) -> float:
        """Choose a zone radius that keeps neighbouring zones apart.

        Args:
            points: Screen positions of every zone.

        Returns:
            About a third of the smallest distance between two zones,
            kept between MIN_ZONE_RADIUS and MAX_ZONE_RADIUS.
        """
        smallest = math.inf
        for index, (x1, y1) in enumerate(points):
            for x2, y2 in points[index + 1:]:
                smallest = min(smallest, math.hypot(x2 - x1, y2 - y1))
        if smallest == math.inf:
            return MAX_ZONE_RADIUS
        return max(MIN_ZONE_RADIUS, min(MAX_ZONE_RADIUS, smallest / 3))

    @property
    def zone_radius(self) -> float:
        """Radius used to draw every zone, in pixels."""
        return self._zone_radius

    def zone_at(self, position: tuple[int, int]) -> str | None:
        """Return the zone under a point of the screen.

        Args:
            position: A pixel position, e.g. the mouse.

        Returns:
            The name of the zone drawn there, or None.
        """
        for name, (x, y) in self._points.items():
            distance = math.hypot(position[0] - x, position[1] - y)
            if distance <= self._zone_radius + 4:
                return name
        return None

    def point(self, zone: str) -> tuple[float, float]:
        """Return the screen position of a zone.

        Args:
            zone: Name of the zone.

        Returns:
            The (x, y) pixel position of the centre of the zone.
        """
        return self._points[zone]
