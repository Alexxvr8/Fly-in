"""Plain text output of a plan, in the format required by the subject."""

from fly_in.render.base import Renderer
from fly_in.simulation.plan import Plan, Position


class TextRenderer(Renderer):
    """Prints one line per turn with the moves of that turn.

    Each move is written as D<id>-<zone>, or D<id>-<connection> for a
    drone flying to a restricted zone. Drones that do not move are left
    out. Subclasses change how a single move looks by overriding
    format_move.
    """

    def format_move(self, drone_id: int, position: Position) -> str:
        """Return the text of one move.

        Args:
            drone_id: Drone number, starting at 1.
            position: Where the drone is at the end of the turn.

        Returns:
            The move as D<id>-<label>, e.g. "D2-roof1".
        """
        return f"D{drone_id}-{position.label}"

    def format_turn(self, plan: Plan, turn: int) -> str:
        """Return the output line of one turn.

        Args:
            plan: The plan to show.
            turn: Turn number, from 1 to plan.nb_turns.

        Returns:
            The moves of the turn, separated by spaces.
        """
        words: list[str] = []
        for drone_id, position in plan.moves(turn):
            words.append(self.format_move(drone_id, position))
        return " ".join(words)

    def lines(self, plan: Plan) -> list[str]:
        """Return every output line of a plan.

        Args:
            plan: The plan to show.

        Returns:
            One line per turn, from turn 1 to the last one.
        """
        return [self.format_turn(plan, turn)
                for turn in range(1, plan.nb_turns + 1)]

    def render(self, plan: Plan) -> None:
        """Print every output line of a plan.

        Args:
            plan: The plan to show.
        """
        for line in self.lines(plan):
            print(line)
