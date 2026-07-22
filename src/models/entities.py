"""Small typed entity and run-state models."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from src.models.tiles import Point


class Direction(str, Enum):
    NORTH = "north"
    EAST = "east"
    SOUTH = "south"
    WEST = "west"

    @property
    def vector(self) -> Point:
        return {
            Direction.NORTH: (0, -1),
            Direction.EAST: (1, 0),
            Direction.SOUTH: (0, 1),
            Direction.WEST: (-1, 0),
        }[self]


@dataclass(frozen=True, slots=True)
class Guard:
    position: Point
    facing: Direction
    vision_range: int


@dataclass(slots=True)
class AgentState:
    position: Point
    has_keycard: bool = False
    detected: bool = False
    step_count: int = 0
    locked_door_attempts: int = 0


@dataclass(slots=True)
class KeycardState:
    position: Point
    collected: bool = False


@dataclass(slots=True)
class ExtractionState:
    position: Point
    locked: bool = True

