"""Naive efficiency baseline that ignores visible-tile risk."""

from __future__ import annotations

from src.agents.base import AgentPlanner, PlanResult
from src.models.scene import TacticalScene


class ShortestPathAgent(AgentPlanner):
    agent_type = "shortest"

    def plan(self, scene: TacticalScene) -> PlanResult:
        return self._plan_via_keycard(
            scene, movement_cost=lambda _current, _neighbor: 1.0
        )

