"""Structured validation for every composed scene."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

from src.models.scene import TacticalScene
from src.models.tiles import Point, Tile
from src.perception.vision import guard_field_of_view

_MOVES: tuple[Point, ...] = ((0, -1), (-1, 0), (1, 0), (0, 1))


@dataclass(frozen=True, slots=True)
class ValidationReport:
    errors: tuple[str, ...] = ()
    metrics: dict[str, int | float | bool] = field(default_factory=dict)

    @property
    def is_valid(self) -> bool:
        return not self.errors

    def summary(self) -> str:
        return "valid" if self.is_valid else "; ".join(self.errors)


def validate_scene(scene: TacticalScene) -> ValidationReport:
    """Collect all invariant violations instead of silently accepting a map."""

    errors: list[str] = []
    tile_map = scene.tile_map

    _expect_single(tile_map.positions(Tile.SPAWN), "spawn", errors)
    _expect_single(tile_map.positions(Tile.EXTRACTION), "extraction", errors)
    _expect_single(tile_map.positions(Tile.KEYCARD), "keycard", errors)
    if len(scene.guards) != 1:
        errors.append(f"expected exactly one guard, found {len(scene.guards)}")
    if tile_map.tile_at(scene.locked_door) is not Tile.LOCKED_DOOR:
        errors.append("extraction approach does not contain a locked door")

    points = [scene.spawn, scene.keycard, scene.extraction, scene.locked_door]
    points.extend(guard.position for guard in scene.guards)
    if any(not tile_map.in_bounds(point) for point in points):
        errors.append("one or more entities are outside map bounds")
    if any(tile_map.tile_at(point) in {Tile.WALL, Tile.VOID} for point in points):
        errors.append("one or more entities are inside a wall")
    if tile_map.width != scene.config.map_width or tile_map.height != scene.config.map_height:
        errors.append("tile map dimensions do not match the configuration")

    spawn_to_keycard = _reachable(scene, scene.spawn, scene.keycard, has_keycard=False)
    keycard_to_extraction = _reachable(
        scene, scene.keycard, scene.extraction, has_keycard=True
    )
    if not spawn_to_keycard:
        errors.append("spawn cannot reach keycard")
    if not keycard_to_extraction:
        errors.append("keycard cannot reach extraction")
    if not (spawn_to_keycard and keycard_to_extraction):
        errors.append("objective completion is impossible")

    short_internal = set(scene.short_route[1:-1])
    long_internal = set(scene.long_route[1:-1])
    if scene.short_route[0] != scene.long_route[0] or scene.short_route[-1] != scene.long_route[-1]:
        errors.append("route branches do not share exactly the fork and merge endpoints")
    if short_internal & long_internal:
        errors.append("tile route branches intersect before merge")
    if len(scene.short_route) >= len(scene.long_route):
        errors.append("tile short route is not shorter than tile long route")
    if scene.keycard not in scene.long_route:
        errors.append("keycard is not located on the long route")

    if set(scene.semantic_positions) != scene.semantic_graph.node_ids:
        errors.append("not every semantic graph node is represented on the tile map")
    elif any(
        not tile_map.is_walkable(point, has_keycard=True)
        for point in scene.semantic_positions.values()
    ):
        errors.append("a semantic graph node maps to a non-walkable tile")

    visible = guard_field_of_view(tile_map, scene.guard) if scene.guards else frozenset()
    short_visible = len(set(scene.short_route) & visible)
    long_visible = len(set(scene.long_route) & visible)
    if short_visible == 0:
        errors.append("guard does not threaten the short route")
    if long_visible >= short_visible:
        errors.append("long route does not have lower visibility risk")

    metrics: dict[str, int | float | bool] = {
        "short_semantic_length": scene.semantic_graph.short_length,
        "long_semantic_length": scene.semantic_graph.long_length,
        "short_tile_length": len(scene.short_route) - 1,
        "long_tile_length": len(scene.long_route) - 1,
        "short_visible_tiles": short_visible,
        "long_visible_tiles": long_visible,
        "completion_possible": spawn_to_keycard and keycard_to_extraction,
    }
    return ValidationReport(tuple(errors), metrics)


def _expect_single(points: tuple[Point, ...], name: str, errors: list[str]) -> None:
    if len(points) != 1:
        errors.append(f"expected exactly one {name}, found {len(points)}")


def _reachable(
    scene: TacticalScene, start: Point, goal: Point, *, has_keycard: bool
) -> bool:
    blocked = {guard.position for guard in scene.guards}
    queue = deque([start])
    visited = {start}
    while queue:
        current = queue.popleft()
        if current == goal:
            return True
        for dx, dy in _MOVES:
            neighbor = (current[0] + dx, current[1] + dy)
            if neighbor in visited or neighbor in blocked:
                continue
            if not scene.tile_map.is_walkable(neighbor, has_keycard=has_keycard):
                continue
            visited.add(neighbor)
            queue.append(neighbor)
    return False

