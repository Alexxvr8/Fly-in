"""Decomposition of a time-expanded flow into one route per drone."""

from fly_in.flow.time_expanded import TimeExpandedNetwork
from fly_in.simulation.plan import Plan, Position


class FlowDecomposer:
    """Turns the flow of a solved time-expanded network into a Plan.

    Each unit of flow is followed from the source to the sink, using up
    the flow of every edge it crosses; the nodes it goes through give
    the position of one drone at each turn.

    Attributes:
        _expanded: The time-expanded network, with its flow computed.
        _network: The underlying flow network.
        _nb_drones: Number of units of flow to follow.
        _used: How many units of flow have already been followed through
            each edge.
    """

    def __init__(self, expanded: TimeExpandedNetwork,
                 nb_drones: int) -> None:
        """Store the solved network to decompose.

        Args:
            expanded: The time-expanded network after a max-flow run.
            nb_drones: Number of drones, equal to the flow sent.
        """
        self._expanded = expanded
        self._network = expanded.network
        self._nb_drones = nb_drones
        self._used: dict[int, int] = {}

    def _available(self, edge: int) -> int:
        """Return the flow of an edge that has not been followed yet.

        Args:
            edge: Id of the edge.

        Returns:
            The remaining flow, always 0 for reverse twins.
        """
        if edge % 2 == 1:
            return 0
        return self._network.flow(edge) - self._used.get(edge, 0)

    def _next_edge(self, node: int, came_from: str) -> int:
        """Choose the edge to follow out of a node.

        On a shared link node, an edge leading to another zone than the
        one the drone comes from is preferred, so that no drone goes
        back to where it started.

        Args:
            node: Id of the current node.
            came_from: Zone the drone left last.

        Returns:
            The id of an edge with flow left to follow.
        """
        candidates = [edge for edge in self._network.edges_from(node)
                      if self._available(edge) > 0]
        for edge in candidates:
            target = self._expanded.node_key(self._network.target(edge))
            if target.name != came_from:
                return edge
        return candidates[0]

    def _walk(self) -> list[Position]:
        """Follow one unit of flow from the source to the sink.

        Returns:
            The position of the drone at every turn, from 0 to the
            horizon.
        """
        node = self._expanded.source
        positions: dict[int, Position] = {}
        came_from = ""
        while True:
            key = self._expanded.node_key(node)
            if key.kind == "in":
                positions[key.turn] = Position(key.name)
            if node == self._expanded.sink:
                break
            if key.kind == "out":
                came_from = key.name

            edge = self._next_edge(node, came_from)
            self._used[edge] = self._used.get(edge, 0) + 1
            next_node = self._network.target(edge)
            next_key = self._expanded.node_key(next_node)
            if key.kind == "link_out" and next_key.turn > key.turn:
                positions[key.turn] = Position(
                    next_key.name, self._expanded.connection(key.name))
            node = next_node
        return [positions[turn] for turn in range(self._expanded.horizon + 1)]

    def decompose(self) -> Plan:
        """Build the plan of every drone.

        Returns:
            A plan with one route per unit of flow.
        """
        routes: list[list[Position]] = []
        for _ in range(self._nb_drones):
            routes.append(self._walk())
        return Plan(routes)
