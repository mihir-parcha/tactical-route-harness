"""Tactical baseline that trades extra distance for lower guard exposure."""

from __future__ import annotations

from src.agents.base import AgentPlanner, PlanResult
from src.models.scene import TacticalScene
from src.planning.costs import RiskWeights, risk_cost_function


class RiskAwareAgent(AgentPlanner):
    agent_type = "risk"

    def __init__(self, weights: RiskWeights | None = None) -> None:
        self.weights = weights or RiskWeights()

    def plan(self, scene: TacticalScene) -> PlanResult:
        return self._plan_via_keycard(
            scene, movement_cost=risk_cost_function(scene, self.weights)
        )

