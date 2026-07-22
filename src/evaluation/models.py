"""Typed, deterministic records produced by batch evaluation."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class EvaluationRun:
    """One isolated seed, prompt, and agent evaluation."""

    seed: int
    agent_name: str
    prompt: str | None
    theme: str | None
    difficulty: str | None
    map_width: int | None
    map_height: int | None
    selected_route: str | None
    success: bool
    detected: bool | None
    steps: int | None
    reward: int | None
    terminal_reason: str
    path_length: int | None
    exposed_tile_count: int | None
    cumulative_risk: float | None
    tactical_short_score: float | None
    tactical_long_score: float | None
    tactical_confidence_margin: float | None
    defaults_used: bool
    warning_count: int
    error_type: str | None
    error: str | None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class AgentAggregate:
    """Metrics for one agent across all scheduled runs."""

    agent_name: str
    total_runs: int
    successful_runs: int
    failed_runs: int
    execution_failure_count: int
    success_rate: float
    detection_rate: float | None
    average_steps: float | None
    average_reward: float | None
    minimum_reward: int | None
    maximum_reward: int | None
    average_exposed_tiles: float | None
    average_cumulative_risk: float | None
    short_route_selection_rate: float | None
    long_route_selection_rate: float | None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class PromptAggregate:
    """Metrics grouped by one prompt family across seeds and agents."""

    prompt: str | None
    theme: str | None
    difficulty: str | None
    total_runs: int
    successful_runs: int
    failed_runs: int
    execution_failure_count: int
    success_rate: float
    detection_rate: float | None
    average_steps: float | None
    average_reward: float | None
    minimum_reward: int | None
    maximum_reward: int | None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class BatchEvaluationResult:
    """Raw results, grouped metrics, totals, and the requested configuration."""

    runs: tuple[EvaluationRun, ...]
    agent_aggregates: tuple[AgentAggregate, ...]
    prompt_aggregates: tuple[PromptAggregate, ...]
    seed_count: int
    prompt_count: int
    agent_count: int
    total_run_count: int
    successful_execution_count: int
    failed_execution_count: int
    configuration_summary: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "configuration_summary": self.configuration_summary,
            "totals": {
                "seed_count": self.seed_count,
                "prompt_count": self.prompt_count,
                "agent_count": self.agent_count,
                "total_run_count": self.total_run_count,
                "successful_execution_count": self.successful_execution_count,
                "failed_execution_count": self.failed_execution_count,
            },
            "runs": [run.to_dict() for run in self.runs],
            "agent_aggregates": [
                aggregate.to_dict() for aggregate in self.agent_aggregates
            ],
            "prompt_aggregates": [
                aggregate.to_dict() for aggregate in self.prompt_aggregates
            ],
        }
