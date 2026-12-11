"""Maximum flow with the Edmonds-Karp algorithm."""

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

        path: list[int] = []
        node = sink
        while node != source:
            edge = came_by[node]
            path.append(edge)
            node = self._network.target(edge ^ 1)
        return path[::-1]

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
