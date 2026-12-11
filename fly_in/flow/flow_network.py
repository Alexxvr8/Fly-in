"""..."""


class FlowNetwork:

    def __init__(self) -> None:
        self._adjacency: list[list[int]] = []
        self._targets: list[int] = []
        self._capacities: list[int] = []

    @property
    def node_count(self) -> int:
        return len(self._adjacency)

    def add_node(self) -> int:
        self._adjacency.append([])
        return len(self._adjacency) - 1

    def add_edge(self, source: int, target: int, capacity: int) -> int:
        edge = len(self._targets)
        self._targets.append(target)
        self._capacities.append(capacity)
        self._targets.append(source)
        self._capacities.append(0)
        self._adjacency[source].append(edge)
        self._adjacency[target].append(edge + 1)
        return edge

    def edges_from(self, node: int) -> list[int]:
        return self._adjacency[node]

    def target(self, edge: int) -> int:
        return self._targets[edge]

    def residual(self, edge: int) -> int:
        return self._capacities[edge]

    def push(self, edge: int, amount: int) -> None:
        self._capacities[edge] -= amount
        self._capacities[edge ^ 1] += amount

    def flow(self, edge: int) -> int:
        return self._capacities[edge ^ 1]
