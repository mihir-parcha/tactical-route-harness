"""The display-independent engine owns all objective and failure rules."""

import json

from src.agents import PlanResult, RiskAwareAgent, ShortestPathAgent
from src.config import SceneConfig
from src.generation import generate_scene
from src.planning.astar import astar_path
from src.simulation import SimulationEngine, SimulationSession, build_replay_frames


def test_keycard_collection_and_extraction_success() -> None:
    scene = generate_scene(SceneConfig(seed=42))
    result = SimulationEngine(scene).run(RiskAwareAgent())
    assert result.success
    assert result.keycard_collected
    assert any(event.kind == "keycard" for event in result.events)
    assert any(event.kind == "success" for event in result.events)


def test_extraction_door_rejects_agent_without_keycard() -> None:
    scene = generate_scene(SceneConfig(seed=42))
    session = SimulationSession(scene)
    before_door = (scene.locked_door[0] - 1, scene.locked_door[1])
    path = astar_path(
        scene.spawn,
        before_door,
        passable=lambda point: (
            point != scene.guard.position
            and scene.tile_map.is_walkable(point, has_keycard=False)
        ),
    )
    assert path is not None
    for point in path[1:]:
        session.step(point)
    session.step(scene.locked_door)
    assert not session.state.success
    assert not session.state.agent.has_keycard
    assert session.state.agent.locked_door_attempts == 1
    assert session.state.events[-1].kind == "locked_door"


def test_detection_is_sticky_and_penalized() -> None:
    scene = generate_scene(SceneConfig(seed=42))
    result = SimulationEngine(scene).run(ShortestPathAgent())
    assert result.success and result.detected
    assert result.reward_breakdown.detection_penalty == -40


def test_step_limit_causes_clean_failure() -> None:
    scene = generate_scene(SceneConfig(seed=42, maximum_agent_steps=5))
    result = SimulationEngine(scene).run(ShortestPathAgent())
    assert not result.success
    assert result.failure_reason == "step_budget_exceeded"
    assert result.steps == 5
    assert result.reward_breakdown.step_budget_penalty == -20


def test_invalid_move_and_no_path_fail_without_freezing() -> None:
    scene = generate_scene(SceneConfig(seed=42))
    invalid = SimulationEngine(scene).run_plan(
        PlanResult("test", (scene.spawn, scene.extraction))
    )
    no_path = SimulationEngine(scene).run_plan(
        PlanResult("test", (), "unreachable target")
    )
    assert invalid.failure_reason == "invalid_move"
    assert no_path.failure_reason == "no_path"


def test_result_is_json_serializable_and_replay_matches_trajectory() -> None:
    scene = generate_scene(SceneConfig(seed=9))
    result = SimulationEngine(scene).run(RiskAwareAgent())
    assert json.loads(json.dumps(result.to_dict()))["success"] is True
    frames = build_replay_frames(scene, result)
    assert tuple(frame.position for frame in frames) == result.trajectory
    assert frames[-1].reward == result.total_reward

