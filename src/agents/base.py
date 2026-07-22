"""Shared planner contract and keycard-first route assembly."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass

from src.models.scene import TacticalScene
from src.models.tiles import Point
from src.planning.astar import MovementCost, astar_path


@dataclass(frozen=True, slots=True)
class PlanResult:
    agent_type: str
    path: tuple[Point, ...]
    failure_reason: str | None = None

    @property
    def succeeded(self) -> bool:
        return self.failure_reason is None and bool(self.path)


class AgentPlanner(ABC):
    """A deterministic planner that returns a complete objective path."""

    agent_type: str

    @abstractmethod
    def plan(self, scene: TacticalScene) -> PlanResult:
        raise NotImplementedError

    def _plan_via_keycard(
        self,
        scene: TacticalScene,
        *,
        movement_cost: MovementCost,
    ) -> PlanResult:
        blocked = frozenset(guard.position for guard in scene.guards)

        def passable(has_keycard: bool) -> Callable[[Point], bool]:
            return lambda point: (
                point not in blocked
                and scene.tile_map.is_walkable(point, has_keycard=has_keycard)
            )

        to_keycard = astar_path(
            scene.spawn,
            scene.keycard,
            passable=passable(False),
            movement_cost=movement_cost,
        )
        if to_keycard is None:
            return PlanResult(self.agent_type, (), "keycard is unreachable")
        to_extraction = astar_path(
            scene.keycard,
            scene.extraction,
            passable=passable(True),
            movement_cost=movement_cost,
        )
        if to_extraction is None:
            return PlanResult(self.agent_type, (), "extraction is unreachable after keycard")
        path = to_keycard + to_extraction[1:]
        return PlanResult(self.agent_type, path)

