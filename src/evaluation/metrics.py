"""Deterministic aggregation for batch evaluation records."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from statistics import fmean
from typing import TypeVar

from src.evaluation.models import AgentAggregate, EvaluationRun, PromptAggregate

Number = TypeVar("Number", int, float)


def aggregate_agents(
    runs: Sequence[EvaluationRun], agent_names: Sequence[str]
) -> tuple[AgentAggregate, ...]:
    """Aggregate agents in the caller's stable requested order."""

    return tuple(
        _aggregate_agent(name, tuple(run for run in runs if run.agent_name == name))
        for name in agent_names
    )


def aggregate_prompts(
    runs: Sequence[EvaluationRun], prompts: Sequence[str | None]
) -> tuple[PromptAggregate, ...]:
    """Aggregate prompt families in their stable evaluation order."""

    return tuple(
        _aggregate_prompt(prompt, tuple(run for run in runs if run.prompt == prompt))
        for prompt in prompts
    )


def _aggregate_agent(name: str, runs: tuple[EvaluationRun, ...]) -> AgentAggregate:
    completed = tuple(run for run in runs if run.error is None)
    rewards = _present(run.reward for run in completed)
    route_runs = tuple(run for run in completed if run.selected_route is not None)
    total = len(runs)
    successful = sum(run.success for run in runs)
    return AgentAggregate(
        agent_name=name,
        total_runs=total,
        successful_runs=successful,
        failed_runs=total - successful,
        execution_failure_count=total - len(completed),
        success_rate=_rate(successful, total) or 0.0,
        detection_rate=_rate(
            sum(bool(run.detected) for run in completed), len(completed)
        ),
        average_steps=_mean(_present(run.steps for run in completed)),
        average_reward=_mean(rewards),
        minimum_reward=min(rewards) if rewards else None,
        maximum_reward=max(rewards) if rewards else None,
        average_exposed_tiles=_mean(
            _present(run.exposed_tile_count for run in completed)
        ),
        average_cumulative_risk=_mean(
            _present(run.cumulative_risk for run in completed)
        ),
        short_route_selection_rate=_rate(
            sum(run.selected_route == "short" for run in route_runs), len(route_runs)
        ),
        long_route_selection_rate=_rate(
            sum(run.selected_route == "long" for run in route_runs), len(route_runs)
        ),
    )


def _aggregate_prompt(
    prompt: str | None, runs: tuple[EvaluationRun, ...]
) -> PromptAggregate:
    completed = tuple(run for run in runs if run.error is None)
    rewards = _present(run.reward for run in completed)
    total = len(runs)
    successful = sum(run.success for run in runs)
    metadata = completed[0] if completed else runs[0] if runs else None
    return PromptAggregate(
        prompt=prompt,
        theme=metadata.theme if metadata else None,
        difficulty=metadata.difficulty if metadata else None,
        total_runs=total,
        successful_runs=successful,
        failed_runs=total - successful,
        execution_failure_count=total - len(completed),
        success_rate=_rate(successful, total) or 0.0,
        detection_rate=_rate(
            sum(bool(run.detected) for run in completed), len(completed)
        ),
        average_steps=_mean(_present(run.steps for run in completed)),
        average_reward=_mean(rewards),
        minimum_reward=min(rewards) if rewards else None,
        maximum_reward=max(rewards) if rewards else None,
    )


def _present(values: Iterable[Number | None]) -> tuple[Number, ...]:
    return tuple(value for value in values if value is not None)


def _mean(values: Sequence[int | float]) -> float | None:
    return fmean(values) if values else None


def _rate(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator else None
