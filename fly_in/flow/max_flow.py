"""Maximum flow (Edmonds-Karp) and minimum-cost flow (SPFA)."""

from collections import deque

from fly_in.flow.flow_network import FlowNetwork


class MaxFlow:
    """Edmonds-Karp maximum flow on a FlowNetwork.

    Repeatedly finds the shortest path with free capacity (BFS) in the
    residual network and sends as much flow as possible through it.

    Attributes:
        _network: The network the flow is computed on; it keeps the
            resulting flow on its edges.
    """

    def __init__(self, network: FlowNetwork) -> None:
        """Store the network to compute the flow on.

        Args:
            network: The flow network.
        """
        self._network = network

    def _build_path(self, came_by: dict[int, int], source: int,
                    sink: int) -> list[int]:
        """Rebuild a path from the edge used to reach each node.

        Args:
            came_by: For each reached node, the edge it was reached by.
            source: Node the path starts from.
            sink: Node the path ends at.

        Returns:
            The ids of the edges of the path, from source to sink.
        """
        path: list[int] = []
        node = sink
        while node != source:
            edge = came_by[node]
            path.append(edge)
            node = self._network.target(edge ^ 1)
        return path[::-1]

    def _find_path(self, source: int, sink: int) -> list[int] | None:
        """Find a shortest path with free capacity using BFS.

        Args:
            source: Node the flow leaves.
            sink: Node the flow reaches.

        Returns:
            The ids of the edges of the path, from source to sink, or
            None if the sink cannot be reached.
        """
        came_by: dict[int, int] = {}
        visited: set[int] = {source}
        queue: deque[int] = deque([source])
        while queue:
            node = queue.popleft()
            if node == sink:
                break
            for edge in self._network.edges_from(node):
                next_node = self._network.target(edge)
                if (self._network.residual(edge) > 0
                        and next_node not in visited):
                    visited.add(next_node)
                    came_by[next_node] = edge
                    queue.append(next_node)
        if sink not in visited:
            return None
        return self._build_path(came_by, source, sink)

    def run(self, source: int, sink: int, limit: int) -> int:
        """Send as much flow as possible, up to a limit.

        Args:
            source: Node the flow leaves.
            sink: Node the flow reaches.
            limit: Maximum flow needed; the search stops once reached.

        Returns:
            The flow sent, which is the maximum flow if it is below
            limit, and limit otherwise.
        """
        total = 0
        while total < limit:
            path = self._find_path(source, sink)
            if path is None:
                break
            bottleneck = min(self._network.residual(edge) for edge in path)
            remaining = limit - total
            amount = min(bottleneck, remaining)
            for edge in path:
                self._network.push(edge, amount)
            total += amount
        return total


class MinCostFlow(MaxFlow):
    """Maximum flow of minimum total cost.

    Same augmenting loop as MaxFlow, but each augmenting path is the
    cheapest one in the residual network instead of the one with the
    fewest edges. Reverse twins have negative costs, so the cheapest
    path is found with the queue-based Bellman-Ford algorithm (SPFA)
    rather than Dijkstra.
    """

    def _find_path(self, source: int, sink: int) -> list[int] | None:
        """Find the cheapest path with free capacity.

        Args:
            source: Node the flow leaves.
            sink: Node the flow reaches.

        Returns:
            The ids of the edges of the cheapest path, from source to
            sink, or None if the sink cannot be reached.
        """
        distance: dict[int, int] = {source: 0}
        came_by: dict[int, int] = {}
        queue: deque[int] = deque([source])
        in_queue: set[int] = {source}
        while queue:
            node = queue.popleft()
            in_queue.discard(node)
            for edge in self._network.edges_from(node):
                if self._network.residual(edge) <= 0:
                    continue
                next_node = self._network.target(edge)
                new_distance = distance[node] + self._network.cost(edge)
                if (next_node not in distance
                        or new_distance < distance[next_node]):
                    distance[next_node] = new_distance
                    came_by[next_node] = edge
                    if next_node not in in_queue:
                        in_queue.add(next_node)
                        queue.append(next_node)
        if sink not in distance:
            return None
        return self._build_path(came_by, source, sink)
