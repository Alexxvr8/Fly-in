"""Time-expanded flow network: the map copied once per turn."""

from dataclasses import dataclass

from fly_in.flow.flow_network import FlowNetwork
from fly_in.graph.graph import Graph
from fly_in.models.connection import Connection

UNREACHABLE = 10 ** 9


@dataclass(frozen=True)
class TimeNode:
    """Label of a node of the time-expanded network.

    Attributes:
        kind: "in" or "out" for the two halves of a zone, "link_in" or
            "link_out" for the two halves of a connection.
        name: Name of the zone or of the connection.
        turn: Turn the node belongs to.
    """

    kind: str
    name: str
    turn: int


class TimeExpandedNetwork:
    """Flow network where one unit of flow is one drone moving in time.

    Every zone is copied once per turn and split into an "in" and an
    "out" node joined by an edge with the zone capacity. Waiting is an
    edge from a zone to the same zone at the next turn. Every connection
    gets one shared node pair per turn, with the link capacity, used by
    the drones crossing it in both directions. Moving to a restricted
    zone lands two turns later. Entering a zone costs 1, or 0 for a
    priority zone, so a minimum-cost flow prefers priority zones.
    Zone-turn pairs that cannot be part of a path of at most horizon
    turns are not created.

    Attributes:
        _graph: The graph of the map.
        _horizon: Number of turns of the plan.
        _distances_from: Minimum turns from the start hub to each zone.
        _distances_to: Minimum turns from each zone to the end hub.
        _network: The flow network being built.
        _ids: Node id of each label.
        _keys: Label of each node id.
        _connections: Every connection of the graph, indexed by name.
        _source: Node where every drone starts.
        _sink: Node every drone must reach.
    """

    def __init__(self, graph: Graph, horizon: int,
                 distances_from: dict[str, int],
                 distances_to: dict[str, int]) -> None:
        """Build the network for a given number of turns.

        Args:
            graph: The graph of the map.
            horizon: Number of turns of the plan.
            distances_from: Minimum turns from the start hub to each zone.
            distances_to: Minimum turns from each zone to the end hub.
        """
        self._graph = graph
        self._horizon = horizon
        self._distances_from = distances_from
        self._distances_to = distances_to

        self._network = FlowNetwork()

        self._ids: dict[TimeNode, int] = {}
        self._keys: list[TimeNode] = []
        self._connections: dict[str, Connection] = {}

        self._add_zones()
        self._add_connections()

        self._source = self._node("in", self._graph.start, 0)
        self._sink = self._node("out", self._graph.end, horizon)

    def _node(self, kind: str, name: str, turn: int) -> int:
        """Return the id of a labelled node, creating it if needed.

        Args:
            kind: Kind of node ("in", "out", "link_in" or "link_out").
            name: Name of the zone or of the connection.
            turn: Turn the node belongs to.

        Returns:
            The id of the node.
        """
        key = TimeNode(kind, name, turn)
        if key in self._ids:
            return self._ids[key]
        node = self._network.add_node()
        self._ids[key] = node
        self._keys.append(key)
        return node

    def _is_useful(self, zone: str, turn: int) -> bool:
        """Whether a drone can be in a zone at a turn of a valid plan.

        Args:
            zone: Name of the zone.
            turn: Turn number.

        Returns:
            True if the zone can be reached by that turn and the end hub
            can still be reached from it within the horizon.
        """
        from_start = self._distances_from.get(zone, UNREACHABLE)
        to_end = self._distances_to.get(zone, UNREACHABLE)
        return from_start <= turn and turn + to_end <= self._horizon

    def _add_zones(self) -> None:
        """Add the capacity edge of every zone and the waiting edges."""
        for zone in self._graph.zone_names():
            for turn in range(self._horizon + 1):
                if not self._is_useful(zone, turn):
                    continue
                in_node = self._node("in", zone, turn)
                out_node = self._node("out", zone, turn)
                self._network.add_edge(in_node, out_node,
                                       self._graph.capacity(zone))
                if turn < self._horizon and self._is_useful(zone, turn + 1):
                    next_in = self._node("in", zone, turn + 1)
                    self._network.add_edge(out_node, next_in,
                                           self._graph.nb_drones)

    def _add_link(self, connection: Connection, turn: int) -> None:
        """Add the shared link node of a connection for one departure turn.

        Args:
            connection: The connection to add.
            turn: Turn the drones leave their zone; the link is used
                during the next turn.
        """
        link_in: int | None = None
        link_out: int | None = None
        directions = [(connection.zone_a, connection.zone_b),
                      (connection.zone_b, connection.zone_a)]
        for source, target in directions:
            arrival = turn + self._graph.entry_cost(target)
            if (not self._is_useful(source, turn)
                    or not self._is_useful(target, arrival)):
                continue
            if link_in is None or link_out is None:
                link_in = self._node("link_in", connection.name, turn + 1)
                link_out = self._node("link_out", connection.name,
                                      turn + 1)
                self._network.add_edge(link_in, link_out,
                                       connection.max_link_capacity)
            self._network.add_edge(self._node("out", source, turn),
                                   link_in, self._graph.nb_drones)
            entry_cost = 0 if self._graph.is_priority(target) else 1
            self._network.add_edge(link_out,
                                   self._node("in", target, arrival),
                                   self._graph.nb_drones, entry_cost)

    def _add_connections(self) -> None:
        """Add the link nodes of every connection for every turn."""
        for zone in self._graph.zone_names():
            for _, connection in self._graph.neighbors(zone):
                self._connections[connection.name] = connection
        for connection in self._connections.values():
            for turn in range(self._horizon):
                self._add_link(connection, turn)

    @property
    def network(self) -> FlowNetwork:
        """The flow network."""
        return self._network

    @property
    def source(self) -> int:
        """Node where every drone starts: start hub, turn 0."""
        return self._source

    @property
    def sink(self) -> int:
        """Node every drone must reach: end hub, last turn."""
        return self._sink

    @property
    def horizon(self) -> int:
        """Number of turns of the plan."""
        return self._horizon

    def node_key(self, node: int) -> TimeNode:
        """Return the label of a node.

        Args:
            node: Id of the node.

        Returns:
            What the node represents.
        """
        return self._keys[node]

    def connection(self, name: str) -> Connection:
        """Return a connection from its name.

        Args:
            name: Name of the connection, e.g. "hub-roof1".

        Returns:
            The connection with that name.
        """
        return self._connections[name]
