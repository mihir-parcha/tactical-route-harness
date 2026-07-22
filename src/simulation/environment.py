"""Mutable per-run state kept separate from the immutable tactical scene."""

from __future__ import annotations

from dataclasses import dataclass, field

from src.models.entities import AgentState, ExtractionState, KeycardState
from src.models.results import SimulationEvent
from src.models.scene import TacticalScene
from src.models.tiles import Point


@dataclass(slots=True)
class SimulationState:
    scene: TacticalScene
    agent: AgentState = field(init=False)
    keycard: KeycardState = field(init=False)
    extraction: ExtractionState = field(init=False)
    trajectory: list[Point] = field(init=False)
    events: list[SimulationEvent] = field(default_factory=list)
    success: bool = False
    failure_reason: str | None = None

    def __post_init__(self) -> None:
        self.agent = AgentState(self.scene.spawn)
        self.keycard = KeycardState(self.scene.keycard)
        self.extraction = ExtractionState(self.scene.extraction, locked=True)
        self.trajectory = [self.scene.spawn]

    @property
    def terminal(self) -> bool:
        return self.success or self.failure_reason is not None

    def record(self, kind: str, message: str, position: Point | None = None) -> None:
        self.events.append(
            SimulationEvent(
                step=self.agent.step_count,
                kind=kind,
                message=message,
                position=position if position is not None else self.agent.position,
            )
        )

