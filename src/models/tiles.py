"""Static tile types and immutable tile-map storage."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

Point = tuple[int, int]


class Tile(str, Enum):
    """Named static tile values; no unexplained integer encoding is used."""

    VOID = "void"
    WALL = "wall"
    FLOOR = "floor"
    SPAWN = "spawn"
    KEYCARD = "keycard"
    EXTRACTION = "extraction"
    LOCKED_DOOR = "locked_door"
    ROUTE_SHORT = "route_short"
    ROUTE_LONG = "route_long"

    @property
    def is_walkable(self) -> bool:
        return self not in {Tile.VOID, Tile.WALL}


@dataclass(frozen=True, slots=True)
class TileMap:
    """An immutable rectangular grid stored in row-major order."""

    width: int
    height: int
    rows: tuple[tuple[Tile, ...], ...]

    def __post_init__(self) -> None:
        if len(self.rows) != self.height:
            raise ValueError("tile row count does not match map height")
        if any(len(row) != self.width for row in self.rows):
            raise ValueError("tile row width does not match map width")

    def in_bounds(self, point: Point) -> bool:
        x, y = point
        return 0 <= x < self.width and 0 <= y < self.height

    def tile_at(self, point: Point) -> Tile:
        if not self.in_bounds(point):
            return Tile.VOID
        x, y = point
        return self.rows[y][x]

    def is_walkable(self, point: Point, *, has_keycard: bool = False) -> bool:
        tile = self.tile_at(point)
        if tile is Tile.LOCKED_DOOR and not has_keycard:
            return False
        return tile.is_walkable

    def positions(self, tile: Tile) -> tuple[Point, ...]:
        return tuple(
            (x, y)
            for y, row in enumerate(self.rows)
            for x, value in enumerate(row)
            if value is tile
        )

    def signature(self) -> tuple[str, ...]:
        """Return a stable, test-friendly representation of the whole map."""

        return tuple("|".join(tile.value for tile in row) for row in self.rows)

