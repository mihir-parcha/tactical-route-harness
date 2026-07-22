"""Compose a semantic two-route graph into a controlled prefab tile map."""

from __future__ import annotations

import random

from src.config import SceneConfig
from src.generation.prefabs import TileCanvas, join_paths, orthogonal_line, room_prefab
from src.generation.semantic_graph import SemanticGraph
from src.models.entities import Direction, Guard
from src.models.scene import TacticalScene
from src.models.tiles import Point, Tile, TileMap


def compose_scene(
    config: SceneConfig,
    graph: SemanticGraph,
    *,
    attempt_seed: int,
    generation_attempts: int,
) -> TacticalScene:
    """Place the explicit graph as two isolated orthogonal tile branches."""

    rng = random.Random(attempt_seed)
    width, height = config.map_width, config.map_height
    middle_y = height // 2
    fork = (5, middle_y)
    merge = (width - 6, middle_y)
    spawn = (2, middle_y)
    extraction = (width - 3, middle_y)
    locked_door = (width - 4, middle_y)

    long_side, guard_offset = _layout_choices(config, rng)
    long_y = 2 if long_side < 0 else height - 3
    long_route = join_paths(
        orthogonal_line(fork, (fork[0], long_y)),
        orthogonal_line((fork[0], long_y), (merge[0], long_y)),
        orthogonal_line((merge[0], long_y), merge),
    )
    short_route = orthogonal_line(fork, merge)

    guard_x = width // 2 + guard_offset
    guard_position = (guard_x, middle_y - (2 * long_side))
    guard_facing = Direction.SOUTH if long_side > 0 else Direction.NORTH
    guard = Guard(guard_position, guard_facing, config.vision_range)

    canvas = TileCanvas(width, height)
    canvas.stamp(room_prefab(5, 3, "spawn_room"), (0, middle_y - 1))
    canvas.stamp(
        room_prefab(5, 3, "extraction_room"),
        (width - 5, middle_y - 1),
    )
    canvas.carve_path(orthogonal_line(spawn, fork), Tile.FLOOR)
    canvas.carve_path(short_route, Tile.ROUTE_SHORT)
    canvas.carve_path(long_route, Tile.ROUTE_LONG)
    canvas.carve_path(orthogonal_line(merge, extraction), Tile.FLOOR)

    # The guard occupies a two-cell-deep alcove on the side opposite the safe route.
    guard_front = (
        guard_position[0] + guard_facing.vector[0],
        guard_position[1] + guard_facing.vector[1],
    )
    canvas.set(guard_position, Tile.FLOOR)
    canvas.set(guard_front, Tile.FLOOR)

    keycard = long_route[2]
    canvas.set(spawn, Tile.SPAWN)
    canvas.set(keycard, Tile.KEYCARD)
    canvas.set(locked_door, Tile.LOCKED_DOOR)
    canvas.set(extraction, Tile.EXTRACTION)
    canvas.set(fork, Tile.FLOOR)
    canvas.set(merge, Tile.FLOOR)

    tile_map = TileMap(
        width=width,
        height=height,
        rows=tuple(tuple(row) for row in canvas.rows),
    )
    semantic_positions = _place_semantic_nodes(
        graph, spawn, extraction, short_route, long_route, keycard
    )
    return TacticalScene(
        scene_id=f"route-{config.seed}-{attempt_seed}",
        seed=config.seed,
        config=config,
        tile_map=tile_map,
        spawn=spawn,
        keycard=keycard,
        extraction=extraction,
        locked_door=locked_door,
        guards=(guard,),
        semantic_graph=graph,
        semantic_positions=semantic_positions,
        short_route=short_route,
        long_route=long_route,
        generation_attempts=generation_attempts,
    )


def _layout_choices(config: SceneConfig, rng: random.Random) -> tuple[int, int]:
    """Select a bounded theme layout while preserving the Checkpoint 1 default."""

    if config.theme in {"laboratory", "research facility"}:
        return -1, rng.choice((0, 2))
    if config.theme in {"warehouse", "bunker"}:
        return 1, rng.choice((-2, 0))
    if config.theme == "office":
        return rng.choice((-1, 1)), rng.choice((0, 2))
    return rng.choice((-1, 1)), rng.choice((-2, 0, 2))


def _place_semantic_nodes(
    graph: SemanticGraph,
    spawn: Point,
    extraction: Point,
    short_route: tuple[Point, ...],
    long_route: tuple[Point, ...],
    keycard: Point,
) -> dict[str, Point]:
    positions = {
        graph.spawn_id: spawn,
        graph.fork_id: short_route[0],
        graph.merge_id: short_route[-1],
        graph.extraction_id: extraction,
    }
    short_nodes = graph.short_branch[1:-1]
    for node_id, point in zip(short_nodes, _sample_internal(short_route, len(short_nodes)), strict=True):
        positions[node_id] = point

    long_nodes = graph.long_branch[1:-1]
    positions[long_nodes[0]] = keycard
    remaining_points = tuple(point for point in long_route[3:-1] if point != keycard)
    for node_id, point in zip(
        long_nodes[1:], _sample_internal(remaining_points, len(long_nodes) - 1), strict=True
    ):
        positions[node_id] = point
    return positions


def _sample_internal(path: tuple[Point, ...], count: int) -> tuple[Point, ...]:
    if count == 0:
        return ()
    if len(path) < count:
        raise ValueError("tile branch is too short to represent its semantic nodes")
    indices = [((index + 1) * len(path)) // (count + 1) for index in range(count)]
    return tuple(path[min(index, len(path) - 1)] for index in indices)
