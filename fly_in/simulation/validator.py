"""Validator that checks a plan against every rule of the subject."""

from fly_in.errors import InvalidPlanError
from fly_in.graph.graph import Graph
from fly_in.models.connection import Connection
from fly_in.simulation.plan import Plan, Position
from fly_in.simulation.state import Occupancy


class PlanValidator:
    """Checks that a plan respects every movement and capacity rule.

    The validator does not know how the plan was built, so it can check
    the output of any pathfinding algorithm.

    Attributes:
        _graph: The graph of the map the plan is checked against.
    """

    def __init__(self, graph: Graph) -> None:
        """Store the graph to check plans against.

        Args:
            graph: The graph of the map.
        """
        self._graph = graph

    def _find_connection(self, source: str, target: str) -> Connection | None:
        """Return the connection between two neighbor zones.

        Args:
            source: Zone the drone leaves.
            target: Zone the drone enters.

        Returns:
            The connection from source to target, or None if the zones
            are not neighbors.
        """
        for neighbor, connection in self._graph.neighbors(source):
            if neighbor == target:
                return connection
        return None

    def _check_shape(self, plan: Plan) -> None:
        """Check that the plan has one full route per drone of the map.

        Args:
            plan: The plan to check.

        Raises:
            InvalidPlanError: If the number of drones is wrong or the
                routes do not all have the same length.
        """
        if plan.nb_drones != self._graph.nb_drones:
            raise InvalidPlanError(
                0, f"plan has {plan.nb_drones} drones, "
                   f"expected {self._graph.nb_drones}")

        expected_length = plan.nb_turns + 1
        for drone_id in range(1, plan.nb_drones + 1):
            length = plan.route_length(drone_id)
            if length != expected_length:
                raise InvalidPlanError(
                    0, f"drone D{drone_id} has {length} positions, "
                       f"expected {expected_length}")

    def _check_endpoints(self, plan: Plan) -> None:
        """Check that every drone starts at the start and ends at the end.

        Args:
            plan: The plan to check.

        Raises:
            InvalidPlanError: If a drone does not start at the start hub
                or is not at the end hub after the last turn.
        """
        start = Position(self._graph.start)
        end = Position(self._graph.end)

        for drone_id in range(1, plan.nb_drones + 1):
            if plan.position(drone_id, 0) != start:
                raise InvalidPlanError(
                    0, f"drone D{drone_id} does not start at the start hub")
            if plan.position(drone_id, plan.nb_turns) != end:
                raise InvalidPlanError(
                    plan.nb_turns,
                    f"drone D{drone_id} is not at the end hub "
                    f"after the last turn")

    def _check_move(self, drone_id: int, before: Position, after: Position,
                    turn: int, occupancy: Occupancy) -> None:
        """Check one step of one drone and count the connection it uses.

        Args:
            drone_id: Drone number, starting at 1.
            before: Position of the drone at the previous turn.
            after: Position of the drone at this turn.
            turn: Turn number, used in error messages.
            occupancy: Counters of the turn, updated with the connection
                used by the drone, if any.

        Raises:
            InvalidPlanError: If the step breaks a movement rule.
        """
        if before.via is not None:
            if after != Position(before.zone):
                raise InvalidPlanError(
                    turn, f"drone D{drone_id} must reach '{before.zone}' "
                          f"one turn after starting to fly to it")
            return

        if before.zone == self._graph.end:
            if after != before:
                raise InvalidPlanError(
                    turn, f"drone D{drone_id} moved after being delivered")
            return

        if after == before:
            return

        if after.via is not None:
            if self._graph.entry_cost(after.zone) != 2:
                raise InvalidPlanError(
                    turn, f"drone D{drone_id} can only fly over a "
                          f"connection toward a restricted zone")
            if (after.zone, after.via) not in self._graph.neighbors(
                    before.zone):
                raise InvalidPlanError(
                    turn, f"drone D{drone_id} cannot fly from "
                          f"'{before.zone}' to '{after.zone}' "
                          f"over '{after.label}'")
            occupancy.add_link(after.via)
            return

        connection = self._find_connection(before.zone, after.zone)
        if connection is None:
            raise InvalidPlanError(
                turn, f"drone D{drone_id} cannot move from "
                      f"'{before.zone}' to '{after.zone}'")
        if self._graph.entry_cost(after.zone) == 2:
            raise InvalidPlanError(
                turn, f"drone D{drone_id} must fly over a connection "
                      f"to enter restricted zone '{after.zone}'")
        occupancy.add_link(connection)

    def _check_capacities(self, occupancy: Occupancy, turn: int) -> None:
        """Check the zone and connection counts of a turn.

        Args:
            occupancy: Counters of the turn.
            turn: Turn number, used in error messages.

        Raises:
            InvalidPlanError: If a zone or a connection is over capacity.
        """
        for zone, count in occupancy.zone_counts.items():
            capacity = self._graph.capacity(zone)
            if count > capacity:
                raise InvalidPlanError(
                    turn, f"zone '{zone}' holds {count} drones, "
                          f"capacity {capacity}")
        for connection, count in occupancy.link_counts.items():
            if count > connection.max_link_capacity:
                raise InvalidPlanError(
                    turn, f"connection '{connection.name}' is used by "
                          f"{count} drones, "
                          f"capacity {connection.max_link_capacity}")

    def validate(self, plan: Plan) -> None:
        """Check a whole plan, turn by turn.

        Args:
            plan: The plan to check.

        Raises:
            InvalidPlanError: If the plan breaks any rule, with the turn
                where it happens.
        """
        self._check_shape(plan)
        self._check_endpoints(plan)
        for turn in range(1, plan.nb_turns + 1):
            occupancy = Occupancy()
            for drone_id in range(1, plan.nb_drones + 1):
                before = plan.position(drone_id, turn - 1)
                after = plan.position(drone_id, turn)
                self._check_move(drone_id, before, after, turn, occupancy)
                if after.via is None:
                    occupancy.add_zone(after.zone)
            self._check_capacities(occupancy, turn)
