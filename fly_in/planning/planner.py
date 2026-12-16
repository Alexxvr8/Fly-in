"""Planner that finds the optimal plan for a map."""

from fly_in.errors import UnsolvableMapError
from fly_in.flow.max_flow import MaxFlow, MinCostFlow
from fly_in.flow.time_expanded import TimeExpandedNetwork
from fly_in.graph.graph import Graph
from fly_in.graph.shortest_path import ShortestPaths
from fly_in.planning.decomposer import FlowDecomposer
from fly_in.simulation.plan import Plan


class Planner:
    """Finds the plan that delivers every drone in the fewest turns.

    The number of turns starts at the time a single drone needs and
    grows by one until a max-flow on the time-expanded network carries
    every drone. The first number that works is the optimum. For that
    number, a minimum-cost flow then picks, among all optimal plans,
    the one that goes through the most priority zones.

    Attributes:
        _graph: The graph of the map.
    """

    def __init__(self, graph: Graph) -> None:
        """Store the graph to plan on.

        Args:
            graph: The graph of the map.
        """
        self._graph = graph

    def _try_horizon(
        self, horizon: int, distances_from: dict[str, int],
        distances_to: dict[str, int]
    ) -> bool:
        """Check whether every drone can arrive within a number of turns.

        Args:
            horizon: Number of turns to try.
            distances_from: Minimum turns from the start hub to each zone.
            distances_to: Minimum turns from each zone to the end hub.

        Returns:
            True if a max-flow carries every drone.
        """
        expanded = TimeExpandedNetwork(self._graph, horizon, distances_from,
                                       distances_to)
        flow = MaxFlow(expanded.network).run(expanded.source, expanded.sink,
                                             self._graph.nb_drones)
        return flow == self._graph.nb_drones

    def _build_plan(
        self, horizon: int, distances_from: dict[str, int],
        distances_to: dict[str, int]
    ) -> Plan:
        """Build the plan that uses the most priority zones.

        Args:
            horizon: Number of turns of the plan, already known to fit.
            distances_from: Minimum turns from the start hub to each zone.
            distances_to: Minimum turns from each zone to the end hub.

        Returns:
            The plan given by a minimum-cost flow on a fresh network.
        """
        expanded = TimeExpandedNetwork(self._graph, horizon, distances_from,
                                       distances_to)
        MinCostFlow(expanded.network).run(expanded.source, expanded.sink,
                                          self._graph.nb_drones)
        return FlowDecomposer(expanded, self._graph.nb_drones).decompose()

    def plan(self) -> Plan:
        """Compute the optimal plan.

        The number of turns that fits is searched by galloping: horizons
        lowest, lowest + 1, lowest + 3, lowest + 7... are tried until
        one fits, and then a binary search finds the smallest one
        between the last that failed and the first that fitted. This
        works because a plan that fits in T turns also fits in T + 1,
        and it needs far fewer max-flow runs than trying every horizon.

        Returns:
            A plan that delivers every drone in the minimum number of
            turns.

        Raises:
            UnsolvableMapError: If no path links the start hub to the end
                hub, or if no plan is found within the turn limit.
        """
        shortest = ShortestPaths(self._graph)
        shortest.path(self._graph.start, self._graph.end)
        distances_from = shortest.distances_from(self._graph.start)
        distances_to = shortest.distances_to(self._graph.end)

        lowest = distances_from[self._graph.end]
        max_horizon = lowest + 2 * self._graph.nb_drones
        known_bad = lowest - 1
        horizon = lowest
        step = 1

        while not self._try_horizon(horizon, distances_from, distances_to):
            known_bad = horizon
            if horizon == max_horizon:
                raise UnsolvableMapError("no plan found within the turn limit")
            horizon = min(horizon + step, max_horizon)
            step *= 2

        while horizon - known_bad > 1:
            middle = (known_bad + horizon) // 2
            if self._try_horizon(middle, distances_from, distances_to):
                horizon = middle
            else:
                known_bad = middle
        return self._build_plan(horizon, distances_from, distances_to)
