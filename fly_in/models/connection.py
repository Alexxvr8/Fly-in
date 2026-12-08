"""..."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Connection:
    zone_a: str
    zone_b: str
    max_link_capacity: int = 1

    @property
    def key(self) -> frozenset[str]:
        return frozenset({self.zone_a, self.zone_b})

    @property
    def name(self) -> str:
        return f"{self.zone_a}-{self.zone_b}"

    def other_end(self, zone_name: str) -> str:
        if zone_name == self.zone_a:
            return self.zone_b
        if zone_name == self.zone_b:
            return self.zone_a
        raise ValueError(f"'{zone_name}' is not an end of {self.name}")
