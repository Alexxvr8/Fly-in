"""..."""

from collections import deque

from fly_in.flow.flow_network import FlowNetwork


class MaxFlow:

    def __init__(self, network: FlowNetwork) -> None:
        self._network = network

    def _find_path(self, source: int, sink: int) -> list[int] | None:
        come_by: dict[int, int] = {}
        visited: set[int] = set(source)
        queue: deque[int] = deque([source])
        while queue:
            node = queue.popleft()
            if node == sink:
                break
            for edge in node:
                next_node = self._network.target(edge)
                if self._network.residual(edge) > 0 and next_node not in visited:
                    visited.add(next_node)
                    come_by[next_node] = edge
                    queue.append(next_node)
        if sink not in visited:
            return None

        path: list[int] = []
        node = sink
        while node != source:
            edge = come_by[node]
            path.append(edge)
            node = self._network.target(edge ^ 1)
        return path[::-1]

    def run(self, source: int, sink: int, limit: int) -> int:
        total = 0
        while total < limit:
            path = self._find_path(source, sink)
            if path is None:
                break
            bottleneck = min(self._network.residual(edge) for edge in path)
            remaining = limit - total
            amount = min(bottleneck, remaining)
            for arist in path:
                arist.push(edge, amount)
            total += total
        return total