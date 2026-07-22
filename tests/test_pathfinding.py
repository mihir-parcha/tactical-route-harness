"""Tile A* handles success, unreachable goals, locks, and tactical risk."""

from src.agents import RiskAwareAgent, ShortestPathAgent
from src.config import SceneConfig
from src.generation import generate_scene
from src.models.tiles import Tile, TileMap
from src.perception import guard_field_of_view
from src.planning.astar import astar_path


def test_shortest_path_reaches_target() -> None:
    tile_map = TileMap(4, 1, ((Tile.FLOOR,) * 4,))
    path = astar_path((0, 0), (3, 0), passable=tile_map.is_walkable)
    assert path == ((0, 0), (1, 0), (2, 0), (3, 0))


def test_unreachable_target_fails_safely() -> None:
    tile_map = TileMap(
        3,
        3,
        (
            (Tile.FLOOR, Tile.WALL, Tile.FLOOR),
            (Tile.WALL, Tile.WALL, Tile.WALL),
            (Tile.FLOOR, Tile.WALL, Tile.FLOOR),
        ),
    )
    assert astar_path((0, 0), (2, 2), passable=tile_map.is_walkable) is None


def test_risk_aware_path_differs_and_has_lower_exposure() -> None:
    scene = generate_scene(SceneConfig(seed=42))
    shortest = ShortestPathAgent().plan(scene)
    risk = RiskAwareAgent().plan(scene)
    visible = guard_field_of_view(scene.tile_map, scene.guard)
    assert shortest.succeeded and risk.succeeded
    assert shortest.path != risk.path
    assert sum(p in visible for p in risk.path) < sum(p in visible for p in shortest.path)


def test_locked_extraction_is_blocked_before_keycard() -> None:
    scene = generate_scene(SceneConfig(seed=42))
    goal = scene.extraction
    start = scene.short_route[-1]
    without_key = astar_path(
        start,
        goal,
        passable=lambda point: scene.tile_map.is_walkable(point, has_keycard=False),
    )
    with_key = astar_path(
        start,
        goal,
        passable=lambda point: scene.tile_map.is_walkable(point, has_keycard=True),
    )
    assert without_key is None
    assert with_key is not None and with_key[-1] == goal

