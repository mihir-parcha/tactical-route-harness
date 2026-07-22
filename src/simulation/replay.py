"""Pure replay-frame derivation from an already completed RunResult."""

from __future__ import annotations

from dataclasses import dataclass

from src.models.results import RunResult, SimulationEvent
from src.models.scene import TacticalScene
from src.models.tiles import Point


@dataclass(frozen=True, slots=True)
class ReplayFrame:
    index: int
    position: Point
    has_keycard: bool
    detected: bool
    reward: int
    current_event: str
    terminal_status: str


def build_replay_frames(scene: TacticalScene, result: RunResult) -> tuple[ReplayFrame, ...]:
    """Create display state without rerunning planner or simulation logic."""

    keycard_step = _first_event_step(result.events, "keycard")
    detected_step = _first_event_step(result.events, "detected")
    frames: list[ReplayFrame] = []
    for index, position in enumerate(result.trajectory):
        has_keycard = keycard_step is not None and index >= keycard_step
        detected = detected_step is not None and index >= detected_step
        events = tuple(event for event in result.events if event.step == index)
        current_event = events[-1].message if events else f"Step {index}"
        reward = -index + (15 if has_keycard else 0) + (-40 if detected else 0)
        terminal_status = "running"
        if index == len(result.trajectory) - 1:
            reward = result.total_reward
            terminal_status = "success" if result.success else result.failure_reason or "failure"
        frames.append(
            ReplayFrame(
                index=index,
                position=position,
                has_keycard=has_keycard,
                detected=detected,
                reward=reward,
                current_event=current_event,
                terminal_status=terminal_status,
            )
        )
    return tuple(frames)


def _first_event_step(
    events: tuple[SimulationEvent, ...], kind: str
) -> int | None:
    return next((event.step for event in events if event.kind == kind), None)

