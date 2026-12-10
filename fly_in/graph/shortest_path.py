"""Shortest paths in turns between zones, using Dijkstra's algorithm."""

import heapq

from fly_in.errors import UnsolvableMapError
from fly_in.graph.graph import Graph


class ShortestPaths:
    """Minimum number of turns between zones of a graph.

    Ties between paths with the same number of turns are broken in favor
    of the path that goes through more priority zones.

    Attributes:
        _graph: The graph the paths are computed on.
    """

    def __init__(self, graph: Graph) -> None:
        """Store the graph to compute paths on.

        Args:
            graph: The graph of the map.
        """
        self._graph = graph

    def _dijkstra(
        self, source: str, backward: bool
    ) -> tuple[dict[str, tuple[int, int]], dict[str, str]]:
        """Run Dijkstra's algorithm from a zone.

        The cost of each zone is a tuple (turns, -priority_zones), so the
        comparison prefers fewer turns and, on equal turns, more priority
        zones.

        Args:
            source: Zone the search starts from.
            backward: If False, compute the cost of going from source to
                every zone. If True, compute the cost of going from every
                zone to source.

        Returns:
            The best cost of every reachable zone, and the zone each one
            is reached from on its best path.
        """
        best: dict[str, tuple[int, int]] = {source: (0, 0)}
        previous: dict[str, str] = {}
        queue: list[tuple[int, int, str]] = [(0, 0, source)]

        while queue:
            turns, bonus, zone = heapq.heappop(queue)
            if (turns, bonus) > best[zone]:
                continue
            for neighbor, _ in self._graph.neighbors(zone):
                paid_zone = zone if backward else neighbor
                new_turns = turns + self._graph.entry_cost(paid_zone)
                new_bonus = (bonus - 1 if self._graph.is_priority(paid_zone)
                             else bonus)
                new_cost = (new_turns, new_bonus)
                if neighbor not in best or new_cost < best[neighbor]:
                    best[neighbor] = new_cost
                    previous[neighbor] = zone
                    heapq.heappush(queue, (new_turns, new_bonus, neighbor))
        return best, previous

    def distances_from(self, source: str) -> dict[str, int]:
        """Return the minimum turns from a zone to every reachable zone.

        Args:
            source: Zone the drones leave from.

        Returns:
            Minimum number of turns to reach each zone, indexed by name.
            Unreachable zones are absent.
        """
        best, _ = self._dijkstra(source, False)
        return {zone: cost[0] for zone, cost in best.items()}

    def distances_to(self, target: str) -> dict[str, int]:
        """Return the minimum turns from every zone to a target zone.

        Args:
            target: Zone the drones go to.

        Returns:
            Minimum number of turns from each zone to the target, indexed
            by name. Zones that cannot reach the target are absent.
        """
        best, _ = self._dijkstra(target, True)
        return {zone: cost[0] for zone, cost in best.items()}

    def path(self, source: str, target: str) -> list[str]:
        """Return the fastest path between two zones.

        On equal turns, the path with more priority zones is chosen.

        Args:
            source: Zone the path starts from.
            target: Zone the path ends at.

        Returns:
            Zone names from source to target, both included.

        Raises:
            UnsolvableMapError: If target cannot be reached from source.
        """
        best, previous = self._dijkstra(source, False)
        if target not in best:
            raise UnsolvableMapError(
                f"no path from '{source}' to '{target}'")
        route: list[str] = [target]
        while route[-1] != source:
            route.append(previous[route[-1]])
        return route[::-1]
