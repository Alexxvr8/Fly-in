"""Tests of the flow network, the max-flow and the min-cost flow."""

from fly_in.flow.flow_network import FlowNetwork
from fly_in.flow.max_flow import MaxFlow, MinCostFlow

TEXTBOOK_EDGES: list[tuple[int, int, int]] = [
    (0, 1, 16), (0, 2, 13), (1, 3, 12), (2, 1, 4), (2, 4, 14),
    (3, 2, 9), (3, 5, 20), (4, 3, 7), (4, 5, 4),
]


def build_textbook() -> tuple[FlowNetwork, list[int]]:
    """Build the classic max-flow example whose maximum flow is 23.

    Returns:
        The network and the ids of its six nodes.
    """
    network = FlowNetwork()
    nodes = [network.add_node() for _ in range(6)]
    for source, target, capacity in TEXTBOOK_EDGES:
        network.add_edge(nodes[source], nodes[target], capacity)
    return network, nodes


def test_edges_and_twins() -> None:
    """Check edge ids, reverse twins, residuals and flow after a push."""
    network = FlowNetwork()
    a, b = network.add_node(), network.add_node()
    edge = network.add_edge(a, b, 5, 3)
    assert (a, b, edge) == (0, 1, 0)
    assert network.node_count == 2
    assert network.edges_from(a) == [0]
    assert network.edges_from(b) == [1]
    assert network.target(edge) == b and network.target(edge ^ 1) == a
    assert network.cost(edge) == 3 and network.cost(edge ^ 1) == -3
    network.push(edge, 2)
    assert network.residual(edge) == 3
    assert network.flow(edge) == 2


def test_max_flow_undoes_a_bad_path() -> None:
    """Check that reverse twins let the algorithm undo a bad choice."""
    network = FlowNetwork()
    s, a, b, t = (network.add_node() for _ in range(4))
    s_a = network.add_edge(s, a, 1)
    network.add_edge(s, b, 1)
    a_b = network.add_edge(a, b, 1)
    network.add_edge(a, t, 1)
    b_t = network.add_edge(b, t, 1)
    for edge in (s_a, a_b, b_t):
        network.push(edge, 1)
    assert MaxFlow(network).run(s, t, 10) == 1
    assert network.flow(a_b) == 0


def test_max_flow_textbook() -> None:
    """Check the classic example and the stop at the limit."""
    network, nodes = build_textbook()
    assert MaxFlow(network).run(nodes[0], nodes[5], 1000) == 23
    network, nodes = build_textbook()
    assert MaxFlow(network).run(nodes[0], nodes[5], 10) == 10


def test_max_flow_without_path() -> None:
    """Check that no flow is sent when the sink cannot be reached."""
    network = FlowNetwork()
    s, t = network.add_node(), network.add_node()
    assert MaxFlow(network).run(s, t, 5) == 0


def test_min_cost_flow_prefers_the_cheap_path() -> None:
    """Check that the cheapest path is used first."""
    network = FlowNetwork()
    s, a, b, t = (network.add_node() for _ in range(4))
    network.add_edge(s, a, 1, 5)
    s_b = network.add_edge(s, b, 1, 1)
    network.add_edge(a, t, 1)
    network.add_edge(b, t, 1)
    assert MinCostFlow(network).run(s, t, 1) == 1
    assert network.flow(s_b) == 1


def test_min_cost_flow_keeps_the_maximum() -> None:
    """Check that costs never lower the maximum flow."""
    network, nodes = build_textbook()
    assert MinCostFlow(network).run(nodes[0], nodes[5], 1000) == 23
