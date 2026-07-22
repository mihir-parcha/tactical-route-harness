"""Deterministic tile-step execution and objective/reward evaluation."""

from __future__ import annotations

from time import perf_counter

from src.agents.base import AgentPlanner, PlanResult
from src.models.results import RunResult
from src.models.rewards import RewardBreakdown
from src.models.scene import TacticalScene
from src.models.tiles import Point, Tile
from src.perception.vision import guard_field_of_view
from src.simulation.environment import SimulationState


class SimulationSession:
    """Execute one movement at a time without importing or initializing Pygame."""

    def __init__(self, scene: TacticalScene) -> None:
        self.scene = scene
        self.state = SimulationState(scene)
        self.visible_tiles = guard_field_of_view(scene.tile_map, scene.guard)
        self._seen_states: set[tuple[Point, bool]] = {(scene.spawn, False)}
        self.state.record("start", "Agent spawned")

    def step(self, target: Point) -> None:
        """Attempt one adjacent action and update all deterministic rules."""

        if self.state.terminal:
            return
        current = self.state.agent.position
        if abs(current[0] - target[0]) + abs(current[1] - target[1]) != 1:
            self._fail("invalid_move", f"Invalid non-adjacent move to {target}")
            return

        if (
            self.scene.tile_map.tile_at(target) is Tile.LOCKED_DOOR
            and not self.state.agent.has_keycard
        ):
            self.state.agent.step_count += 1
            self.state.agent.locked_door_attempts += 1
            self.state.trajectory.append(current)
            self.state.record("locked_door", "Extraction door is locked; keycard required")
            self._check_budget()
            return

        blocked_by_guard = target in {guard.position for guard in self.scene.guards}
        if blocked_by_guard or not self.scene.tile_map.is_walkable(
            target, has_keycard=self.state.agent.has_keycard
        ):
            self._fail("invalid_move", f"Move to blocked tile {target}")
            return

        self.state.agent.position = target
        self.state.agent.step_count += 1
        self.state.trajectory.append(target)
        self.state.record("move", f"Moved to {target}")

        if target in self.visible_tiles and not self.state.agent.detected:
            self.state.agent.detected = True
            self.state.record("detected", "Guard detected the agent")

        if target == self.state.keycard.position and not self.state.keycard.collected:
            self.state.keycard.collected = True
            self.state.agent.has_keycard = True
            self.state.extraction.locked = False
            self.state.record("keycard", "Keycard collected; extraction unlocked")

        if target == self.state.extraction.position:
            if self.state.agent.has_keycard:
                self.state.success = True
                self.state.record("success", "Extraction reached with keycard")
                return
            self.state.agent.locked_door_attempts += 1
            self.state.record("locked_door", "Extraction is locked; keycard required")

        self._check_budget()
        if self.state.terminal:
            return
        state_key = (self.state.agent.position, self.state.agent.has_keycard)
        if state_key in self._seen_states:
            self._fail("repeated_state_loop", "Repeated state loop detected")
            return
        self._seen_states.add(state_key)

    def finish_incomplete_plan(self) -> None:
        if not self.state.terminal:
            self._fail(
                "plan_exhausted_before_extraction",
                "Planned trajectory ended before successful extraction",
            )

    def fail_planning(self, reason: str) -> None:
        if not self.state.terminal:
            self._fail("no_path", f"Planner failed: {reason}")

    def _check_budget(self) -> None:
        if (
            not self.state.success
            and self.state.agent.step_count >= self.scene.config.maximum_agent_steps
        ):
            self._fail("step_budget_exceeded", "Maximum agent step budget exceeded")

    def _fail(self, reason: str, message: str) -> None:
        self.state.failure_reason = reason
        self.state.record("failure", message)


class SimulationEngine:
    """Run a planner to completion and return a typed, JSON-safe result."""

    def __init__(self, scene: TacticalScene) -> None:
        self.scene = scene

    def run(self, planner: AgentPlanner) -> RunResult:
        started = perf_counter()
        plan = planner.plan(self.scene)
        return self.run_plan(plan, started_at=started)

    def run_plan(
        self, plan: PlanResult, *, started_at: float | None = None
    ) -> RunResult:
        """Execute a supplied plan; useful for deterministic fault-path tests."""

        started = perf_counter() if started_at is None else started_at
        session = SimulationSession(self.scene)
        if not plan.succeeded:
            session.fail_planning(plan.failure_reason or "unknown planning failure")
        elif plan.path[0] != self.scene.spawn:
            session.fail_planning("planned path does not begin at spawn")
        else:
            for target in plan.path[1:]:
                session.step(target)
                if session.state.terminal:
                    break
            session.finish_incomplete_plan()
        reward = _evaluate_reward(session.state)
        return RunResult(
            seed=self.scene.seed,
            scene_id=self.scene.scene_id,
            agent_type=plan.agent_type,
            success=session.state.success,
            failure_reason=session.state.failure_reason,
            steps=session.state.agent.step_count,
            detected=session.state.agent.detected,
            keycard_collected=session.state.keycard.collected,
            locked_door_attempts=session.state.agent.locked_door_attempts,
            total_reward=reward.total_reward,
            reward_breakdown=reward,
            trajectory=tuple(session.state.trajectory),
            events=tuple(session.state.events),
            generation_attempts=self.scene.generation_attempts,
            execution_time_seconds=max(0.0, perf_counter() - started),
        )


def _evaluate_reward(state: SimulationState) -> RewardBreakdown:
    step_budget_exceeded = state.failure_reason == "step_budget_exceeded"
    return RewardBreakdown(
        success_reward=100 if state.success else 0,
        keycard_reward=15 if state.keycard.collected else 0,
        detection_penalty=-40 if state.agent.detected else 0,
        step_penalty=-state.agent.step_count,
        failure_penalty=-100 if not state.success else 0,
        locked_door_penalty=-10 * state.agent.locked_door_attempts,
        step_budget_penalty=-20 if step_budget_exceeded else 0,
    )

