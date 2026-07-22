"""Small reliable prefabs used by the controlled tile composer."""

from __future__ import annotations

from dataclasses import dataclass

from src.models.tiles import Point, Tile


@dataclass(frozen=True, slots=True)
class Prefab:
    """A reusable local tile pattern with explicit connectors and semantics."""

    width: int
    height: int
    walkable_cells: frozenset[Point]
    wall_cells: frozenset[Point]
    entry_connector: Point
    exit_connector: Point
    semantic_type: str


class TileCanvas:
    """Mutable construction helper; exported scenes use immutable TileMap rows."""

    def __init__(self, width: int, height: int) -> None:
        self.width = width
        self.height = height
        self.rows = [[Tile.WALL for _ in range(width)] for _ in range(height)]

    def set(self, point: Point, tile: Tile) -> None:
        x, y = point
        if not (0 <= x < self.width and 0 <= y < self.height):
            raise ValueError(f"prefab cell {point} is outside the tile canvas")
        self.rows[y][x] = tile

    def stamp(self, prefab: Prefab, origin: Point, floor_tile: Tile = Tile.FLOOR) -> None:
        ox, oy = origin
        for x, y in prefab.wall_cells:
            self.set((ox + x, oy + y), Tile.WALL)
        for x, y in prefab.walkable_cells:
            self.set((ox + x, oy + y), floor_tile)

    def carve_path(self, path: tuple[Point, ...], tile: Tile) -> None:
        for point in path:
            self.set(point, tile)


def room_prefab(width: int, height: int, semantic_type: str) -> Prefab:
    """Create a rectangular room whose side midpoints are open connectors."""

    if width < 3 or height < 3 or width % 2 == 0 or height % 2 == 0:
        raise ValueError("room dimensions must be odd and at least 3")
    entry = (0, height // 2)
    exit_ = (width - 1, height // 2)
    walkable = {
        (x, y)
        for y in range(1, height - 1)
        for x in range(1, width - 1)
    } | {entry, exit_}
    all_cells = {(x, y) for y in range(height) for x in range(width)}
    return Prefab(
        width=width,
        height=height,
        walkable_cells=frozenset(walkable),
        wall_cells=frozenset(all_cells - walkable),
        entry_connector=entry,
        exit_connector=exit_,
        semantic_type=semantic_type,
    )


def corridor_prefab(length: int, *, horizontal: bool, semantic_type: str) -> Prefab:
    """Create a one-tile-wide orthogonal corridor prefab."""

    if length < 2:
        raise ValueError("corridor length must be at least 2")
    cells = frozenset((index, 0) if horizontal else (0, index) for index in range(length))
    end = (length - 1, 0) if horizontal else (0, length - 1)
    return Prefab(
        width=length if horizontal else 1,
        height=1 if horizontal else length,
        walkable_cells=cells,
        wall_cells=frozenset(),
        entry_connector=(0, 0),
        exit_connector=end,
        semantic_type=semantic_type,
    )


def orthogonal_line(start: Point, end: Point) -> tuple[Point, ...]:
    """Return an inclusive horizontal or vertical line."""

    sx, sy = start
    ex, ey = end
    if sx != ex and sy != ey:
        raise ValueError("orthogonal_line endpoints must share an axis")
    if sx == ex:
        step = 1 if ey >= sy else -1
        return tuple((sx, y) for y in range(sy, ey + step, step))
    step = 1 if ex >= sx else -1
    return tuple((x, sy) for x in range(sx, ex + step, step))


def join_paths(*parts: tuple[Point, ...]) -> tuple[Point, ...]:
    """Join inclusive path segments without duplicating connector cells."""

    joined: list[Point] = []
    for part in parts:
        if not part:
            continue
        joined.extend(part[1:] if joined and joined[-1] == part[0] else part)
    return tuple(joined)

