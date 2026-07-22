"""Sequential, isolated, deterministic multi-agent evaluation."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from src.agents import RiskAwareAgent, ShortestPathAgent, TacticalAgent
from src.config import SceneConfig
from src.evaluation.metrics import aggregate_agents, aggregate_prompts
from src.evaluation.models import BatchEvaluationResult, EvaluationRun
from src.generation import generate_scene
from src.models.scene import TacticalScene
from src.models.tactical import TacticalDecision
from src.perception import guard_field_of_view
from src.prompting import compile_scene_prompt
from src.simulation import SimulationEngine

SUPPORTED_EVALUATION_AGENTS = ("shortest", "risk", "tactical")
SingleRunEvaluator = Callable[[int, str, str | None], EvaluationRun]


def evaluate_batch(
    seeds: Sequence[int],
    agent_names: Sequence[str] = SUPPORTED_EVALUATION_AGENTS,
    prompts: Sequence[str | None] = (None,),
    *,
    single_run_evaluator: SingleRunEvaluator | None = None,
) -> BatchEvaluationResult:
    """Evaluate every prompt/seed/agent combination without aborting on errors."""

    ordered_seeds = tuple(seeds)
    ordered_agents = tuple(agent_names)
    ordered_prompts = tuple(prompts)
    if not ordered_seeds:
        raise ValueError("batch evaluation requires at least one seed")
    if not ordered_agents:
        raise ValueError("batch evaluation requires at least one agent")
    if not ordered_prompts:
        raise ValueError("batch evaluation requires at least one prompt family")
    unsupported = tuple(
        name for name in ordered_agents if name not in SUPPORTED_EVALUATION_AGENTS
    )
    if unsupported:
        raise ValueError(f"unsupported evaluation agents: {', '.join(unsupported)}")

    evaluator = single_run_evaluator or evaluate_single_run
    runs: list[EvaluationRun] = []
    for prompt in ordered_prompts:
        for seed in ordered_seeds:
            for agent_name in ordered_agents:
                try:
                    runs.append(evaluator(seed, agent_name, prompt))
                except Exception as exc:  # deliberate per-run isolation boundary
                    runs.append(_failed_run(seed, agent_name, prompt, exc))

    frozen_runs = tuple(runs)
    execution_failures = sum(run.error is not None for run in frozen_runs)
    return BatchEvaluationResult(
        runs=frozen_runs,
        agent_aggregates=aggregate_agents(frozen_runs, ordered_agents),
        prompt_aggregates=aggregate_prompts(frozen_runs, ordered_prompts),
        seed_count=len(ordered_seeds),
        prompt_count=len(ordered_prompts),
        agent_count=len(ordered_agents),
        total_run_count=len(frozen_runs),
        successful_execution_count=len(frozen_runs) - execution_failures,
        failed_execution_count=execution_failures,
        configuration_summary={
            "seeds": list(ordered_seeds),
            "agents": list(ordered_agents),
            "prompts": list(ordered_prompts),
        },
    )


def evaluate_single_run(seed: int, agent_name: str, prompt: str | None) -> EvaluationRun:
    """Generate, plan, and simulate one independent experiment."""

    prompt_result = (
        compile_scene_prompt(prompt, seed_override=seed)
        if prompt is not None
        else None
    )
    config = (
        prompt_result.selected_config
        if prompt_result is not None
        else SceneConfig(seed=seed)
    )
    scene = generate_scene(config)
    planner = _planner(agent_name)
    result = SimulationEngine(scene).run(planner)
    decision = planner.last_decision if isinstance(planner, TacticalAgent) else None
    selected_route = (
        decision.selected_route
        if decision is not None
        else _classify_route(scene, tuple(result.trajectory))
    )
    visible = guard_field_of_view(scene.tile_map, scene.guard)
    exposed = sum(point in visible for point in result.trajectory[1:])
    route_risk = _route_risk(scene, selected_route)
    return EvaluationRun(
        seed=seed,
        agent_name=agent_name,
        prompt=prompt,
        theme=config.theme,
        difficulty=config.difficulty,
        map_width=config.map_width,
        map_height=config.map_height,
        selected_route=selected_route,
        success=result.success,
        detected=result.detected,
        steps=result.steps,
        reward=result.total_reward,
        terminal_reason=result.failure_reason or "success",
        path_length=max(0, len(result.trajectory) - 1),
        exposed_tile_count=exposed,
        cumulative_risk=exposed * route_risk if route_risk is not None else None,
        tactical_short_score=_tactical_value(
            decision, "short_route_assessment", "tactical_score"
        ),
        tactical_long_score=_tactical_value(
            decision, "long_route_assessment", "tactical_score"
        ),
        tactical_confidence_margin=(
            decision.confidence_margin if decision is not None else None
        ),
        defaults_used=prompt_result.used_defaults if prompt_result else True,
        warning_count=len(prompt_result.warnings) if prompt_result else 0,
        error_type=None,
        error=None,
    )


def _planner(agent_name: str):
    if agent_name == "shortest":
        return ShortestPathAgent()
    if agent_name == "risk":
        return RiskAwareAgent()
    if agent_name == "tactical":
        return TacticalAgent()
    raise ValueError(f"unsupported evaluation agent: {agent_name}")


def _classify_route(
    scene: TacticalScene, path: tuple[tuple[int, int], ...]
) -> str | None:
    short_interior = frozenset(scene.short_route[1:-1])
    if any(point in short_interior for point in path):
        return "short"
    keycard_index = scene.long_route.index(scene.keycard)
    long_tail = frozenset(scene.long_route[keycard_index + 1 : -1])
    if any(point in long_tail for point in path):
        return "long"
    return None


def _route_risk(scene: TacticalScene, selected_route: str | None) -> float | None:
    if selected_route == "short":
        return scene.config.short_route_risk
    if selected_route == "long":
        return scene.config.long_route_risk
    return None


def _tactical_value(
    decision: TacticalDecision | None, assessment_name: str, value_name: str
) -> float | None:
    if decision is None:
        return None
    return float(getattr(getattr(decision, assessment_name), value_name))


def _failed_run(
    seed: int, agent_name: str, prompt: str | None, exc: Exception
) -> EvaluationRun:
    """Make an explicit serializable record for a failed execution."""

    return EvaluationRun(
        seed=seed,
        agent_name=agent_name,
        prompt=prompt,
        theme=None,
        difficulty=None,
        map_width=None,
        map_height=None,
        selected_route=None,
        success=False,
        detected=None,
        steps=None,
        reward=None,
        terminal_reason="execution_error",
        path_length=None,
        exposed_tile_count=None,
        cumulative_risk=None,
        tactical_short_score=None,
        tactical_long_score=None,
        tactical_confidence_margin=None,
        defaults_used=prompt is None,
        warning_count=0,
        error_type=type(exc).__name__,
        error=str(exc),
    )
