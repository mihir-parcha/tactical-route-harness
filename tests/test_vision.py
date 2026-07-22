"""Guard perception is forward-only, bounded, and blocked by walls."""

from src.models.entities import Direction, Guard
from src.models.tiles import Tile, TileMap
from src.perception import guard_field_of_view


def _map_with_walls(*walls: tuple[int, int]) -> TileMap:
    rows = [[Tile.FLOOR for _ in range(7)] for _ in range(7)]
    for x, y in walls:
        rows[y][x] = Tile.WALL
    return TileMap(7, 7, tuple(tuple(row) for row in rows))


def test_guard_sees_in_front_but_not_behind() -> None:
    tile_map = _map_with_walls()
    guard = Guard((3, 3), Direction.NORTH, 3)
    visible = guard_field_of_view(tile_map, guard)
    assert (3, 2) in visible
    assert (3, 4) not in visible


def test_wall_blocks_guard_vision() -> None:
    tile_map = _map_with_walls((3, 2))
    guard = Guard((3, 3), Direction.NORTH, 3)
    visible = guard_field_of_view(tile_map, guard)
    assert (3, 1) not in visible


def test_boundary_conditions_do_not_escape_map() -> None:
    tile_map = _map_with_walls()
    guard = Guard((0, 0), Direction.WEST, 5)
    visible = guard_field_of_view(tile_map, guard)
    assert all(tile_map.in_bounds(point) for point in visible)

