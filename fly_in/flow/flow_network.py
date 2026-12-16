"""Directed flow network with residual capacities."""


class FlowNetwork:
    """Directed graph whose edges have a capacity, for max-flow problems.

    Nodes and edges are identified by integers. Every edge is stored
    with a reverse twin right after it: edge e (even) and edge e ^ 1
    (odd). Pushing flow through an edge frees the same amount on its
    twin, which lets the max-flow algorithm undo earlier choices.

    Every edge also has a cost per unit of flow; its twin has the
    opposite cost, so undoing flow gives the cost back.

    Attributes:
        _adjacency: For each node, the ids of the edges leaving it,
            reverse twins included.
        _targets: For each edge, the node it points to.
        _capacities: For each edge, the capacity that is still free.
        _costs: For each edge, the cost of sending one unit through it.
    """

    def __init__(self) -> None:
        """Create an empty network."""
        self._adjacency: list[list[int]] = []
        self._targets: list[int] = []
        self._capacities: list[int] = []
        self._costs: list[int] = []

    @property
    def node_count(self) -> int:
        """Number of nodes in the network."""
        return len(self._adjacency)

    def add_node(self) -> int:
        """Create a new node.

        Returns:
            The id of the new node.
        """
        self._adjacency.append([])
        return len(self._adjacency) - 1

    def add_edge(self, source: int, target: int, capacity: int,
                 cost: int = 0) -> int:
        """Create an edge and its reverse twin.

        Args:
            source: Node the edge leaves.
            target: Node the edge points to.
            capacity: Maximum flow through the edge.
            cost: Cost of sending one unit of flow through the edge.

        Returns:
            The id of the edge; its twin has id + 1.
        """
        edge = len(self._targets)
        self._targets.append(target)
        self._capacities.append(capacity)
        self._costs.append(cost)
        self._targets.append(source)
        self._capacities.append(0)
        self._costs.append(-cost)
        self._adjacency[source].append(edge)
        self._adjacency[target].append(edge + 1)
        return edge

    def edges_from(self, node: int) -> list[int]:
        """Return the ids of the edges leaving a node.

        Args:
            node: Id of the node.

        Returns:
            The edges leaving the node, reverse twins included.
        """
        return self._adjacency[node]

    def target(self, edge: int) -> int:
        """Return the node an edge points to.

        Args:
            edge: Id of the edge.

        Returns:
            The id of the target node.
        """
        return self._targets[edge]

    def cost(self, edge: int) -> int:
        """Return the cost of sending one unit of flow through an edge.

        Args:
            edge: Id of the edge.

        Returns:
            The cost of the edge; negative for a reverse twin.
        """
        return self._costs[edge]

    def residual(self, edge: int) -> int:
        """Return the capacity still free on an edge.

        Args:
            edge: Id of the edge.

        Returns:
            How much more flow the edge accepts; for a reverse twin, how
            much flow can be undone.
        """
        return self._capacities[edge]

    def push(self, edge: int, amount: int) -> None:
        """Send flow through an edge.

        Args:
            edge: Id of the edge.
            amount: Flow to send; must not exceed residual(edge).
        """
        self._capacities[edge] -= amount
        self._capacities[edge ^ 1] += amount

    def flow(self, edge: int) -> int:
        """Return the flow currently going through an edge.

        Args:
            edge: Id of a forward edge, as returned by add_edge.

        Returns:
            The flow sent through the edge.
        """
        return self._capacities[edge ^ 1]
