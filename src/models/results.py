"""Serializable outputs from planning and simulation."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from src.models.rewards import RewardBreakdown
from src.models.tiles import Point


@dataclass(frozen=True, slots=True)
class SimulationEvent:
    step: int
    kind: str
    message: str
    position: Point


@dataclass(frozen=True, slots=True)
class RunResult:
    seed: int
    scene_id: str
    agent_type: str
    success: bool
    failure_reason: str | None
    steps: int
    detected: bool
    keycard_collected: bool
    locked_door_attempts: int
    total_reward: int
    reward_breakdown: RewardBreakdown
    trajectory: tuple[Point, ...]
    events: tuple[SimulationEvent, ...]
    generation_attempts: int
    execution_time_seconds: float

    def to_dict(self) -> dict[str, Any]:
        """Convert to JSON-safe built-in values."""

        return {
            "seed": self.seed,
            "scene_id": self.scene_id,
            "agent_type": self.agent_type,
            "success": self.success,
            "failure_reason": self.failure_reason,
            "steps": self.steps,
            "detected": self.detected,
            "keycard_collected": self.keycard_collected,
            "locked_door_attempts": self.locked_door_attempts,
            "total_reward": self.total_reward,
            "reward_breakdown": self.reward_breakdown.to_dict(),
            "trajectory": [list(point) for point in self.trajectory],
            "events": [
                {**asdict(event), "position": list(event.position)}
                for event in self.events
            ],
            "generation_attempts": self.generation_attempts,
            "execution_time_seconds": self.execution_time_seconds,
        }

