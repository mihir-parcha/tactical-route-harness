"""Complete immutable generated-scene model."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from src.config import SceneConfig
from src.models.entities import Guard
from src.models.tiles import Point, TileMap

if TYPE_CHECKING:
    from src.generation.semantic_graph import SemanticGraph


@dataclass(frozen=True, slots=True)
class TacticalScene:
    """Static source of truth consumed by planners, simulation, and rendering."""

    scene_id: str
    seed: int
    config: SceneConfig
    tile_map: TileMap
    spawn: Point
    keycard: Point
    extraction: Point
    locked_door: Point
    guards: tuple[Guard, ...]
    semantic_graph: SemanticGraph
    semantic_positions: dict[str, Point]
    short_route: tuple[Point, ...]
    long_route: tuple[Point, ...]
    generation_attempts: int = 1

    @property
    def guard(self) -> Guard:
        return self.guards[0]

