"""Readable risk weights for the tactical planner."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from src.models.scene import TacticalScene
from src.models.tiles import Point
from src.perception.vision import guard_field_of_view
from src.planning.astar import manhattan_distance


@dataclass(frozen=True, slots=True)
class RiskWeights:
    base_movement: float = 1.0
    visible_penalty: float = 25.0
    proximity_penalty: float = 3.0
    proximity_radius: int = 3

    def __post_init__(self) -> None:
        if self.base_movement <= 0:
            raise ValueError("base movement cost must be positive")
        if self.visible_penalty < 0 or self.proximity_penalty < 0:
            raise ValueError("risk penalties cannot be negative")
        if self.proximity_radius < 0:
            raise ValueError("proximity radius cannot be negative")


def risk_cost_function(
    scene: TacticalScene, weights: RiskWeights | None = None
) -> Callable[[Point, Point], float]:
    """Build a deterministic per-step cost from the scene's static guard risk."""

    weights = weights or RiskWeights()
    visible = guard_field_of_view(scene.tile_map, scene.guard)
    guard_position = scene.guard.position

    def movement_cost(_current: Point, neighbor: Point) -> float:
        result = weights.base_movement
        if neighbor in visible:
            result += weights.visible_penalty
        distance = manhattan_distance(neighbor, guard_position)
        if distance <= weights.proximity_radius:
            result += weights.proximity_penalty * (
                weights.proximity_radius - distance + 1
            )
        return result

    return movement_cost

