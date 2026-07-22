"""Dependency-free terminal formatting for batch comparisons."""

from __future__ import annotations

from src.evaluation.models import BatchEvaluationResult


def format_batch_summary(result: BatchEvaluationResult) -> str:
    """Return a compact aligned agent comparison and batch totals."""

    header = (
        f"{'Agent':<10} {'Runs':>5} {'Success':>9} {'Detected':>9} "
        f"{'Avg Steps':>10} {'Avg Reward':>11} {'Short':>8} {'Long':>8} {'Errors':>7}"
    )
    rows = ["Tactical Route Harness - Batch Evaluation", header, "-" * len(header)]
    for aggregate in result.agent_aggregates:
        rows.append(
            f"{aggregate.agent_name:<10} "
            f"{aggregate.total_runs:>5} "
            f"{_percent(aggregate.success_rate):>9} "
            f"{_percent(aggregate.detection_rate):>9} "
            f"{_number(aggregate.average_steps):>10} "
            f"{_number(aggregate.average_reward):>11} "
            f"{_percent(aggregate.short_route_selection_rate):>8} "
            f"{_percent(aggregate.long_route_selection_rate):>8} "
            f"{aggregate.execution_failure_count:>7}"
        )
    rows.extend(
        (
            "",
            f"Seeds: {result.seed_count}",
            f"Prompts: {result.prompt_count}",
            f"Agents: {result.agent_count}",
            f"Total runs: {result.total_run_count}",
            f"Failed executions: {result.failed_execution_count}",
        )
    )
    return "\n".join(rows)


def _percent(value: float | None) -> str:
    return "n/a" if value is None else f"{value * 100:.1f}%"


def _number(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.1f}"
