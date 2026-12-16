"""Planner that finds the optimal plan for a map."""

from fly_in.errors import UnsolvableMapError
from fly_in.flow.max_flow import MaxFlow
from fly_in.flow.time_expanded import TimeExpandedNetwork
from fly_in.graph.graph import Graph
from fly_in.graph.shortest_path import ShortestPaths
from fly_in.planning.decomposer import FlowDecomposer
from fly_in.simulation.plan import Plan


class Planner:
    """Finds the plan that delivers every drone in the fewest turns.

    The number of turns starts at the time a single drone needs and
    grows by one until a max-flow on the time-expanded network carries
    every drone. The first number that works is the optimum.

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
    ) -> TimeExpandedNetwork | None:
        """Check whether every drone can arrive within a number of turns.

        Args:
            horizon: Number of turns to try.
            distances_from: Minimum turns from the start hub to each zone.
            distances_to: Minimum turns from each zone to the end hub.

        Returns:
            The network with its flow if every drone fits, None otherwise.
        """
        expanded = TimeExpandedNetwork(self._graph, horizon, distances_from,
                                       distances_to)
        flow = MaxFlow(expanded.network).run(expanded.source, expanded.sink,
                                             self._graph.nb_drones)
        if flow == self._graph.nb_drones:
            return expanded
        return None

    def plan(self) -> Plan:
        """Compute the optimal plan.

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

        horizon = distances_from[self._graph.end]
        max_horizon = horizon + 2 * self._graph.nb_drones
        while horizon <= max_horizon:
            expanded = self._try_horizon(horizon, distances_from,
                                         distances_to)
            if expanded is not None:
                return FlowDecomposer(expanded,
                                      self._graph.nb_drones).decompose()
            horizon += 1
        raise UnsolvableMapError("no plan found within the turn limit")
