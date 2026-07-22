"""Focused Checkpoint 2B tests for inspectable tactical route selection."""

from dataclasses import replace

import pytest

from src.agents import TacticalAgent, TacticalWeights
from src.cli import main
from src.config import SceneConfig
from src.generation import generate_scene
from src.models.entities import Direction
from src.perception import guard_field_of_view
from src.planning.astar import manhattan_distance
from src.planning.route_analysis import is_four_connected
from src.prompting import compile_scene_prompt
from src.simulation import SimulationEngine


def _scene(seed: int = 42):
    return generate_scene(SceneConfig(seed=seed))


def _guard_facing_away_scene():
    scene = _scene()
    opposite = {
        Direction.NORTH: Direction.SOUTH,
        Direction.SOUTH: Direction.NORTH,
        Direction.EAST: Direction.WEST,
        Direction.WEST: Direction.EAST,
    }
    guard = replace(scene.guard, facing=opposite[scene.guard.facing])
    return replace(scene, guards=(guard,))


def test_tactical_decision_is_deterministic() -> None:
    scene = _scene(7)
    first = TacticalAgent().analyze(scene)
    second = TacticalAgent().analyze(scene)
    assert first == second


def test_both_routes_receive_complete_assessments() -> None:
    scene = _scene()
    decision = TacticalAgent().analyze(scene)
    for assessment in (
        decision.short_route_assessment,
        decision.long_route_assessment,
    ):
        assert assessment.path[0] == scene.spawn
        assert assessment.path[-1] == scene.extraction
        assert scene.keycard in assessment.path
        assert assessment.requires_keycard
        assert is_four_connected(assessment.path)


def test_assessment_metrics_match_actual_scene_properties() -> None:
    scene = _scene()
    assessment = TacticalAgent().analyze(scene).short_route_assessment
    visible = guard_field_of_view(scene.tile_map, scene.guard)
    assert assessment.path_length == len(assessment.path) - 1
    assert assessment.exposed_tile_count == sum(
        point in visible for point in assessment.path[1:]
    )
    assert assessment.exposure_ratio == pytest.approx(
        assessment.exposed_tile_count / assessment.path_length
    )
    assert assessment.cumulative_risk == pytest.approx(
        assessment.exposed_tile_count * scene.config.short_route_risk
    )
    assert assessment.minimum_guard_distance == min(
        manhattan_distance(point, scene.guard.position)
        for point in assessment.path
    )
    assert 0.0 <= assessment.estimated_success_likelihood <= 1.0
    assert assessment.expected_penalty >= 0.0


def test_heavily_exposed_shortcut_selects_long_route() -> None:
    scene = generate_scene(
        compile_scene_prompt(
            "Create a difficult bunker with a heavily guarded shortcut",
            seed_override=42,
        ).selected_config
    )
    decision = TacticalAgent().analyze(scene)
    assert decision.short_route_assessment.exposed_tile_count > 0
    assert decision.long_route_assessment.exposed_tile_count == 0
    assert decision.selected_route == "long"


def test_low_exposure_shortcut_can_select_short_route() -> None:
    scene = _guard_facing_away_scene()
    decision = TacticalAgent().analyze(scene)
    assert decision.short_route_assessment.exposed_tile_count == 0
    assert decision.selected_route == "short"


def test_exact_score_tie_resolves_to_short_deterministically() -> None:
    zero_weights = TacticalWeights(
        path_length_weight=0.0,
        exposure_weight=0.0,
        cumulative_risk_weight=0.0,
        guard_proximity_weight=0.0,
        objective_complexity_weight=0.0,
    )
    decision = TacticalAgent(zero_weights).analyze(_scene())
    assert decision.short_route_assessment.tactical_score == 0.0
    assert decision.long_route_assessment.tactical_score == 0.0
    assert decision.selected_route == "short"
    assert decision.confidence_margin == 0.0


def test_explanation_contains_selected_route_distance_and_risk_facts() -> None:
    decision = TacticalAgent().analyze(_scene())
    explanation = decision.explanation.lower()
    assert decision.selected_route in explanation
    assert "tiles longer" in explanation or "tiles shorter" in explanation
    assert "exposed" in explanation
    assert "risk" in explanation
    assert "confidence margin" in explanation or "close decision" in explanation
    assert decision.confidence_margin >= 0.0


def test_tactical_plan_simulates_to_success() -> None:
    scene = _scene()
    agent = TacticalAgent()
    result = SimulationEngine(scene).run(agent)
    assert result.success
    assert result.keycard_collected
    assert result.failure_reason is None
    assert agent.last_decision is not None
    assert tuple(result.trajectory) == agent.last_decision.selected_path


def test_headless_tactical_mode_prints_structured_analysis(
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = main(["--headless", "--agent", "tactical", "--seed", "42"])
    output = capsys.readouterr().out
    assert exit_code == 0
    assert "Agent: tactical" in output
    assert "Tactical analysis:" in output
    assert "Selected route:" in output
    assert "Scores: short=" in output
    assert "Exposed tiles: short=" in output
    assert "Explanation:" in output


def test_prompt_driven_tactical_mode_preserves_prompt_output(
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = main(
        [
            "--headless",
            "--agent",
            "tactical",
            "--prompt",
            "Generate a compact warehouse with a dangerous shortcut and a safer keycard route",
            "--seed",
            "42",
        ]
    )
    output = capsys.readouterr().out
    assert exit_code == 0
    assert "Tactical analysis:" in output
    assert "Prompt configuration:" in output
    assert "Theme: warehouse" in output
    assert "Map size: compact" in output


@pytest.mark.parametrize("seed", [0, 1, 7, 18, 42])
def test_tactical_agent_reaches_terminal_success_across_seeds(seed: int) -> None:
    result = SimulationEngine(_scene(seed)).run(TacticalAgent())
    assert result.success
    assert result.failure_reason is None

