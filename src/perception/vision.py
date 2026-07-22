"""Explainable discrete guard cone with wall-occluded ray checks."""

from __future__ import annotations

from src.models.entities import Direction, Guard
from src.models.tiles import Point, Tile, TileMap


def guard_field_of_view(tile_map: TileMap, guard: Guard) -> frozenset[Point]:
    """Return walkable visible cells in a widening forward-only cone."""

    visible: set[Point] = set()
    gx, gy = guard.position
    for y in range(max(0, gy - guard.vision_range), min(tile_map.height, gy + guard.vision_range + 1)):
        for x in range(max(0, gx - guard.vision_range), min(tile_map.width, gx + guard.vision_range + 1)):
            point = (x, y)
            forward, lateral = _forward_and_lateral(guard.facing, x - gx, y - gy)
            if not 1 <= forward <= guard.vision_range:
                continue
            if abs(lateral) > forward // 2:
                continue
            if tile_map.tile_at(point) in {Tile.WALL, Tile.VOID}:
                continue
            if has_line_of_sight(tile_map, guard.position, point):
                visible.add(point)
    return frozenset(visible)


def has_line_of_sight(tile_map: TileMap, start: Point, target: Point) -> bool:
    """Return whether a Bresenham ray reaches target without crossing a wall."""

    if not tile_map.in_bounds(start) or not tile_map.in_bounds(target):
        return False
    line = _bresenham_line(start, target)
    return all(tile_map.tile_at(point) not in {Tile.WALL, Tile.VOID} for point in line[1:])


def _forward_and_lateral(direction: Direction, dx: int, dy: int) -> tuple[int, int]:
    if direction is Direction.NORTH:
        return -dy, dx
    if direction is Direction.SOUTH:
        return dy, dx
    if direction is Direction.EAST:
        return dx, dy
    return -dx, dy


def _bresenham_line(start: Point, end: Point) -> tuple[Point, ...]:
    x0, y0 = start
    x1, y1 = end
    dx = abs(x1 - x0)
    dy = abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    error = dx - dy
    points: list[Point] = []
    while True:
        points.append((x0, y0))
        if (x0, y0) == (x1, y1):
            break
        doubled = 2 * error
        if doubled > -dy:
            error -= dy
            x0 += sx
        if doubled < dx:
            error += dx
            y0 += sy
    return tuple(points)

