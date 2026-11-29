"""Data models: Parcel and Vehicle."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Parcel:
    pid: str
    dest: str        # delivery node in the city graph
    weight: int      # kg
    volume: int      # litres
    priority: int    # 1 (low) .. 5 (critical)
    deadline: float  # hours from shift start

    @property
    def score(self) -> int:
        """SwiftScore: urgency-weighted profit used as the knapsack value.
        Higher priority and tighter deadline => higher score."""
        return round(self.priority * 10 + 60 / (1 + self.deadline))


@dataclass
class Vehicle:
    cap_weight: int = 40        # kg
    cap_volume: int = 50        # litres
    speed_kmph: float = 30.0
    service_min: float = 5.0    # time spent at each stop
    reload_min: float = 15.0    # time to reload at depot between trips
