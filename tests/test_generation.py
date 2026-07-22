"""Generated tiles preserve the semantic two-route objective invariants."""

from src.config import SceneConfig
from src.generation import generate_scene, validate_scene
from src.models.tiles import Tile


def test_same_seed_creates_same_map_and_entities() -> None:
    first = generate_scene(SceneConfig(seed=91))
    second = generate_scene(SceneConfig(seed=91))
    assert first.tile_map.signature() == second.tile_map.signature()
    assert first.guard == second.guard
    assert first.keycard == second.keycard


def test_required_tiles_and_guard_exist() -> None:
    scene = generate_scene(SceneConfig(seed=2))
    assert scene.tile_map.positions(Tile.SPAWN) == (scene.spawn,)
    assert scene.tile_map.positions(Tile.KEYCARD) == (scene.keycard,)
    assert scene.tile_map.positions(Tile.EXTRACTION) == (scene.extraction,)
    assert len(scene.guards) == 1
    assert scene.tile_map.tile_at(scene.locked_door) is Tile.LOCKED_DOOR


def test_entities_are_walkable_and_inside_boundaries() -> None:
    scene = generate_scene(SceneConfig(seed=3))
    points = (scene.spawn, scene.keycard, scene.extraction, scene.guard.position)
    assert all(scene.tile_map.in_bounds(point) for point in points)
    assert all(scene.tile_map.tile_at(point) is not Tile.WALL for point in points)
    assert scene.tile_map.width == scene.config.map_width
    assert scene.tile_map.height == scene.config.map_height


def test_two_route_structure_and_objective_reachability() -> None:
    scene = generate_scene(SceneConfig(seed=42))
    report = validate_scene(scene)
    assert report.is_valid, report.errors
    assert set(scene.short_route[1:-1]).isdisjoint(scene.long_route[1:-1])
    assert len(scene.short_route) < len(scene.long_route)
    assert scene.keycard in scene.long_route
    assert report.metrics["completion_possible"] is True
    assert report.metrics["short_visible_tiles"] > report.metrics["long_visible_tiles"]


def test_all_semantic_nodes_are_composed_to_walkable_tiles() -> None:
    scene = generate_scene(SceneConfig(seed=5))
    assert set(scene.semantic_positions) == scene.semantic_graph.node_ids
    assert all(
        scene.tile_map.is_walkable(point, has_keycard=True)
        for point in scene.semantic_positions.values()
    )

