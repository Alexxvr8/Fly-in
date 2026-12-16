"""Common interface of every way of showing a plan."""

from abc import ABC, abstractmethod

from fly_in.simulation.plan import Plan


class Renderer(ABC):
    """Shows a plan to the user."""

    @abstractmethod
    def render(self, plan: Plan) -> None:
        """Show a plan.

        Args:
            plan: The plan to show.
        """
        ...
