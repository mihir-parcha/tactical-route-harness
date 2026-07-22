"""Top-down tactical tile, route, cone, entity, and trajectory drawing."""

from __future__ import annotations

import pygame

from src.models.results import RunResult
from src.models.scene import TacticalScene
from src.models.tiles import Point, Tile
from src.perception.vision import guard_field_of_view
from src.simulation.replay import ReplayFrame

_TILE_COLORS = {
    Tile.VOID: (10, 12, 16),
    Tile.WALL: (38, 44, 54),
    Tile.FLOOR: (92, 99, 108),
    Tile.SPAWN: (45, 142, 92),
    Tile.KEYCARD: (196, 158, 45),
    Tile.EXTRACTION: (112, 58, 68),
    Tile.LOCKED_DOOR: (142, 54, 54),
    Tile.ROUTE_SHORT: (132, 82, 76),
    Tile.ROUTE_LONG: (65, 96, 128),
}


class TacticalRenderer:
    def __init__(self, tile_size: int) -> None:
        self.tile_size = tile_size

    def draw(
        self,
        surface: pygame.Surface,
        scene: TacticalScene,
        result: RunResult,
        frame: ReplayFrame,
    ) -> None:
        self._draw_tiles(surface, scene, frame)
        self._draw_vision(surface, scene)
        self._draw_path(surface, result.trajectory, (224, 224, 224), 2)
        traversed = result.trajectory[: frame.index + 1]
        self._draw_path(surface, traversed, (65, 220, 235), 4)
        self._draw_guard(surface, scene)
        self._draw_agent(surface, frame)

    def _draw_tiles(
        self, surface: pygame.Surface, scene: TacticalScene, frame: ReplayFrame
    ) -> None:
        size = self.tile_size
        for y, row in enumerate(scene.tile_map.rows):
            for x, tile in enumerate(row):
                color = _TILE_COLORS[tile]
                if tile is Tile.KEYCARD and frame.has_keycard:
                    color = _TILE_COLORS[Tile.ROUTE_LONG]
                if tile in {Tile.EXTRACTION, Tile.LOCKED_DOOR} and frame.has_keycard:
                    color = (45, 145, 110)
                rect = pygame.Rect(x * size, y * size, size, size)
                pygame.draw.rect(surface, color, rect)
                pygame.draw.rect(surface, (25, 29, 36), rect, 1)

        if not frame.has_keycard:
            key_rect = self._cell_rect(scene.keycard).inflate(-size // 2, -size // 2)
            pygame.draw.rect(surface, (255, 219, 74), key_rect, border_radius=3)
            pygame.draw.rect(surface, (55, 48, 20), key_rect, 2, border_radius=3)

    def _draw_vision(self, surface: pygame.Surface, scene: TacticalScene) -> None:
        overlay = pygame.Surface((self.tile_size, self.tile_size), pygame.SRCALPHA)
        overlay.fill((245, 199, 68, 78))
        for x, y in guard_field_of_view(scene.tile_map, scene.guard):
            surface.blit(overlay, (x * self.tile_size, y * self.tile_size))

    def _draw_path(
        self,
        surface: pygame.Surface,
        path: tuple[Point, ...],
        color: tuple[int, int, int],
        width: int,
    ) -> None:
        if len(path) < 2:
            return
        pygame.draw.lines(surface, color, False, [self._center(p) for p in path], width)

    def _draw_guard(self, surface: pygame.Surface, scene: TacticalScene) -> None:
        center = self._center(scene.guard.position)
        radius = max(6, self.tile_size // 3)
        pygame.draw.circle(surface, (225, 83, 72), center, radius)
        dx, dy = scene.guard.facing.vector
        tip = (center[0] + dx * radius * 2, center[1] + dy * radius * 2)
        pygame.draw.line(surface, (255, 225, 202), center, tip, 4)

    def _draw_agent(self, surface: pygame.Surface, frame: ReplayFrame) -> None:
        color = (245, 91, 91) if frame.detected else (66, 213, 233)
        pygame.draw.circle(
            surface,
            color,
            self._center(frame.position),
            max(6, self.tile_size // 3),
        )
        pygame.draw.circle(
            surface,
            (17, 28, 34),
            self._center(frame.position),
            max(6, self.tile_size // 3),
            2,
        )

    def _cell_rect(self, point: Point) -> pygame.Rect:
        return pygame.Rect(
            point[0] * self.tile_size,
            point[1] * self.tile_size,
            self.tile_size,
            self.tile_size,
        )

    def _center(self, point: Point) -> Point:
        half = self.tile_size // 2
        return (point[0] * self.tile_size + half, point[1] * self.tile_size + half)

