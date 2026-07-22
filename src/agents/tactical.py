"""Deterministic tactical agent with explicit route metrics and scoring."""

from __future__ import annotations

from dataclasses import dataclass, replace

from src.agents.base import AgentPlanner, PlanResult
from src.errors import PlanningError
from src.models.scene import TacticalScene
from src.models.tactical import RouteAssessment, TacticalDecision
from src.models.tiles import Point
from src.perception.vision import guard_field_of_view
from src.planning.astar import astar_path, manhattan_distance
from src.planning.route_analysis import is_four_connected, movement_steps


@dataclass(frozen=True, slots=True)
class TacticalWeights:
    """Central lower-is-better score weights; defaults sum to 1.0."""

    path_length_weight: float = 0.50
    exposure_weight: float = 0.28
    cumulative_risk_weight: float = 0.15
    guard_proximity_weight: float = 0.05
    objective_complexity_weight: float = 0.02

    def __post_init__(self) -> None:
        values = (
            self.path_length_weight,
            self.exposure_weight,
            self.cumulative_risk_weight,
            self.guard_proximity_weight,
            self.objective_complexity_weight,
        )
        if any(value < 0 for value in values):
            raise ValueError("tactical score weights cannot be negative")


class TacticalAgent(AgentPlanner):
    """Compare both guaranteed branches, choose one, and retain the decision."""

    agent_type = "tactical"

    def __init__(self, weights: TacticalWeights | None = None) -> None:
        self.weights = weights or TacticalWeights()
        self.last_decision: TacticalDecision | None = None

    def plan(self, scene: TacticalScene) -> PlanResult:
        try:
            self.last_decision = self.analyze(scene)
        except PlanningError as exc:
            self.last_decision = None
            return PlanResult(self.agent_type, (), str(exc))
        return PlanResult(self.agent_type, self.last_decision.selected_path)

    def analyze(self, scene: TacticalScene) -> TacticalDecision:
        """Return the deterministic decision without executing the simulation."""

        short_path, long_path = _build_candidate_paths(scene)
        short_raw = _measure_route(scene, "short", short_path)
        long_raw = _measure_route(scene, "long", long_path)
        short, long = self._score_assessments(short_raw, long_raw, scene)

        # Exact ties prefer the short route for deterministic movement efficiency.
        selected = short if short.tactical_score <= long.tactical_score else long
        margin = abs(short.tactical_score - long.tactical_score)
        explanation = _explain(selected.route_name, short, long, margin)
        return TacticalDecision(
            selected_route=selected.route_name,
            selected_path=selected.path,
            short_route_assessment=short,
            long_route_assessment=long,
            explanation=explanation,
            confidence_margin=margin,
        )

    def _score_assessments(
        self,
        short: RouteAssessment,
        long: RouteAssessment,
        scene: TacticalScene,
    ) -> tuple[RouteAssessment, RouteAssessment]:
        max_length = max(short.path_length, long.path_length, 1)
        max_risk = max(short.cumulative_risk, long.cumulative_risk)

        def score(assessment: RouteAssessment) -> RouteAssessment:
            normalized_length = assessment.path_length / max_length
            normalized_risk = (
                assessment.cumulative_risk / max_risk if max_risk > 0 else 0.0
            )
            distance_scale = scene.guard.vision_range + 2
            proximity_penalty = max(
                0.0,
                (distance_scale - assessment.minimum_guard_distance) / distance_scale,
            )
            keycard_detour = 0.0 if assessment.keycard_on_route else 1.0
            tactical_score = (
                self.weights.path_length_weight * normalized_length
                + self.weights.exposure_weight * assessment.exposure_ratio
                + self.weights.cumulative_risk_weight * normalized_risk
                + self.weights.guard_proximity_weight * proximity_penalty
                + self.weights.objective_complexity_weight * keycard_detour
            )
            return replace(assessment, tactical_score=tactical_score)

        return score(short), score(long)


def _build_candidate_paths(
    scene: TacticalScene,
) -> tuple[tuple[Point, ...], tuple[Point, ...]]:
    blocked = frozenset(guard.position for guard in scene.guards)

    def passable(point: Point, *, has_keycard: bool) -> bool:
        return point not in blocked and scene.tile_map.is_walkable(
            point, has_keycard=has_keycard
        )

    fork = scene.short_route[0]
    merge = scene.short_route[-1]
    spawn_to_fork = astar_path(
        scene.spawn,
        fork,
        passable=lambda point: passable(point, has_keycard=False),
    )
    merge_to_extraction = astar_path(
        merge,
        scene.extraction,
        passable=lambda point: passable(point, has_keycard=True),
    )
    if spawn_to_fork is None:
        raise PlanningError("tactical analysis could not reach the route fork")
    if merge_to_extraction is None:
        raise PlanningError("tactical analysis could not reach extraction from merge")
    try:
        keycard_index = scene.long_route.index(scene.keycard)
    except ValueError as exc:
        raise PlanningError("keycard is not represented on the long route") from exc
    if keycard_index <= 0:
        raise PlanningError("keycard must appear after the route fork")

    to_keycard = spawn_to_fork + scene.long_route[1 : keycard_index + 1]
    back_to_fork = tuple(reversed(scene.long_route[:keycard_index]))
    extraction_tail = merge_to_extraction[1:]
    short_path = (
        to_keycard
        + back_to_fork
        + scene.short_route[1:]
        + extraction_tail
    )
    long_path = (
        to_keycard
        + scene.long_route[keycard_index + 1 :]
        + extraction_tail
    )
    if not is_four_connected(short_path) or not is_four_connected(long_path):
        raise PlanningError("tactical candidate path is not four-connected")
    return short_path, long_path


def _measure_route(
    scene: TacticalScene, route_name: str, path: tuple[Point, ...]
) -> RouteAssessment:
    visible = guard_field_of_view(scene.tile_map, scene.guard)
    path_length = movement_steps(path)
    exposed_count = sum(point in visible for point in path[1:])
    exposure_ratio = exposed_count / path_length if path_length else 0.0
    configured_risk = (
        scene.config.short_route_risk
        if route_name == "short"
        else scene.config.long_route_risk
    )
    cumulative_risk = exposed_count * configured_risk
    minimum_distance = min(
        manhattan_distance(point, scene.guard.position) for point in path
    )
    distance_scale = scene.guard.vision_range + 2
    proximity_penalty = max(
        0.0, (distance_scale - minimum_distance) / distance_scale
    )
    estimated_failure = min(
        0.95,
        exposure_ratio * (1.0 + configured_risk) * 3.0
        + proximity_penalty * 0.10,
    )
    branch = scene.short_route if route_name == "short" else scene.long_route
    keycard_on_route = scene.keycard in branch

    strengths: list[str] = []
    weaknesses: list[str] = []
    if exposed_count == 0:
        strengths.append("no guard-visible movement tiles")
    else:
        weaknesses.append(f"{exposed_count} guard-visible movement tiles")
    if route_name == "short":
        strengths.append("shorter branch geometry")
    if keycard_on_route:
        strengths.append("keycard lies directly on the branch")
    else:
        weaknesses.append("requires returning from the keycard to the fork")
    if minimum_distance <= scene.guard.vision_range:
        weaknesses.append(f"passes within {minimum_distance} tiles of the guard")

    return RouteAssessment(
        route_name=route_name,
        path=path,
        path_length=path_length,
        exposed_tile_count=exposed_count,
        exposure_ratio=exposure_ratio,
        cumulative_risk=cumulative_risk,
        configured_route_risk=configured_risk,
        minimum_guard_distance=minimum_distance,
        requires_keycard=scene.config.requires_keycard,
        keycard_on_route=keycard_on_route,
        expected_penalty=estimated_failure * 40.0,
        estimated_success_likelihood=1.0 - estimated_failure,
        tactical_score=0.0,
        strengths=tuple(strengths),
        weaknesses=tuple(weaknesses),
    )


def _explain(
    selected_route: str,
    short: RouteAssessment,
    long: RouteAssessment,
    margin: float,
) -> str:
    distance_difference = abs(long.path_length - short.path_length)
    if selected_route == "long":
        risk_reduction = (
            100.0 * (short.cumulative_risk - long.cumulative_risk)
            / short.cumulative_risk
            if short.cumulative_risk > 0
            else 0.0
        )
        reason = (
            f"Selected long safe route. It is {distance_difference} tiles longer, "
            f"but changes exposed tiles from {short.exposed_tile_count} to "
            f"{long.exposed_tile_count} and lowers cumulative risk by "
            f"{max(0.0, risk_reduction):.0f}%. The safety gain outweighs the "
            "additional distance."
        )
    else:
        reason = (
            f"Selected short route. It is {distance_difference} tiles shorter, "
            f"with {short.exposed_tile_count} exposed tiles versus "
            f"{long.exposed_tile_count} on the long route and cumulative risk "
            f"{short.cumulative_risk:.2f} versus {long.cumulative_risk:.2f}. "
            "The distance advantage outweighs the measured risk."
        )
    if margin < 0.05:
        return f"{reason} This was a close decision (confidence margin {margin:.3f})."
    return f"{reason} Confidence margin: {margin:.3f}."

