"""Transparent reward components for one completed simulation run."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True, slots=True)
class RewardBreakdown:
    success_reward: int = 0
    keycard_reward: int = 0
    detection_penalty: int = 0
    step_penalty: int = 0
    failure_penalty: int = 0
    locked_door_penalty: int = 0
    step_budget_penalty: int = 0

    @property
    def total_reward(self) -> int:
        return sum(asdict(self).values())

    def to_dict(self) -> dict[str, int]:
        data = asdict(self)
        data["total_reward"] = self.total_reward
        return data

