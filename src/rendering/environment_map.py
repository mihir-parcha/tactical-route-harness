"""Environment-specific, non-interactive map presentation for Pygame."""

from __future__ import annotations

from collections.abc import Callable

import pygame

from src.models.scene import TacticalScene
from src.models.tiles import Tile
from src.rendering import theme
from src.rendering.environment_style import EnvironmentStyle
from src.simulation.replay import ReplayFrame


class EnvironmentMapPainter:
    """Paint scene tiles without changing any simulation or collision state."""

    def __init__(self, tile_size: int) -> None:
        self.tile_size = tile_size

    def draw(
        self,
        surface: pygame.Surface,
        map_rect: pygame.Rect,
        scene: TacticalScene,
        frame: ReplayFrame,
        style: EnvironmentStyle,
    ) -> None:
        palette = style.palette
        pygame.draw.rect(surface, palette.field, map_rect)

        for y, row in enumerate(scene.tile_map.rows):
            for x, tile in enumerate(row):
                rect = self._cell_rect(map_rect, x, y)
                if tile is Tile.VOID:
                    pygame.draw.rect(surface, palette.field, rect)
                    pygame.draw.rect(surface, palette.grid, rect, 1)
                elif tile is Tile.WALL:
                    self._draw_wall(surface, rect, x, y, style)
                else:
                    self._draw_floor(surface, rect, x, y, style)

        # Props are a second pass so neighboring wall tiles read as grouped
        # furniture/equipment rather than isolated game blocks.
        prop_drawer = self._prop_drawer(style.family)
        for y, row in enumerate(scene.tile_map.rows):
            for x, tile in enumerate(row):
                if tile is not Tile.WALL:
                    continue
                rect = self._cell_rect(map_rect, x, y)
                prop_drawer(surface, rect, x, y, style)

        self._draw_access_door(surface, map_rect, scene, frame, style)

    def _draw_floor(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        x: int,
        y: int,
        style: EnvironmentStyle,
    ) -> None:
        palette = style.palette
        alternate = self._floor_alternate(x, y, style.variant_index)
        pygame.draw.rect(surface, palette.floor_alt if alternate else palette.floor, rect)

        family = style.family
        if family == "warehouse":
            self._warehouse_floor(surface, rect, x, y, style)
        elif family == "office":
            self._office_floor(surface, rect, x, y, style)
        elif family == "laboratory":
            self._laboratory_floor(surface, rect, x, y, style)
        elif family == "research facility":
            self._research_floor(surface, rect, x, y, style)
        elif family == "training facility":
            self._training_floor(surface, rect, x, y, style)
        else:
            self._bunker_floor(surface, rect, x, y, style)
        pygame.draw.rect(surface, palette.grid, rect, 1)

    def _draw_wall(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        x: int,
        y: int,
        style: EnvironmentStyle,
    ) -> None:
        palette = style.palette
        pygame.draw.rect(surface, palette.wall, rect)

        family = style.family
        if family == "warehouse":
            # Structural steel frame with recessed storage bay.
            pygame.draw.rect(surface, palette.wall_edge, rect, 1)
            inset = rect.inflate(-max(5, rect.width // 5), -max(5, rect.height // 5))
            pygame.draw.rect(surface, palette.fixture_dark, inset)
            pygame.draw.line(surface, palette.fixture, inset.midleft, inset.midright, 1)
        elif family == "office":
            # Warm interior partitions; occasional glass-panel edge.
            pygame.draw.line(surface, palette.wall_edge, rect.topleft, rect.topright, 2)
            pygame.draw.line(surface, palette.fixture_dark, rect.bottomleft, rect.bottomright, 2)
            if (x + 2 * y + style.variant_index) % 7 == 0:
                glass = rect.inflate(-6, -7)
                pygame.draw.rect(surface, palette.accent_dim, glass)
                pygame.draw.rect(surface, palette.accent, glass, 1)
        elif family == "laboratory":
            # Sealed clean-room panels with a blue service channel.
            pygame.draw.rect(surface, palette.wall_edge, rect, 1)
            pygame.draw.line(
                surface,
                palette.accent_dim,
                (rect.x + 2, rect.y + 4),
                (rect.right - 2, rect.y + 4),
                2,
            )
            inner = rect.inflate(-8, -8)
            pygame.draw.rect(surface, palette.fixture_dark, inner, 1)
        elif family == "research facility":
            # Double-skinned secure wall with access-status node.
            pygame.draw.rect(surface, palette.wall_edge, rect, 1)
            pygame.draw.rect(surface, palette.fixture_dark, rect.inflate(-6, -6), 1)
            if (x * 3 + y + style.variant_index) % 11 == 0:
                pygame.draw.circle(surface, palette.accent, (rect.right - 5, rect.y + 5), 2)
        elif family == "training facility":
            # Modular practice wall with removable bracing.
            pygame.draw.rect(surface, palette.wall_edge, rect, 1)
            if (x + y + style.variant_index) % 4 == 0:
                pygame.draw.line(surface, palette.fixture, rect.bottomleft, rect.topright, 2)
            else:
                pygame.draw.line(surface, palette.fixture_dark, rect.topleft, rect.bottomright, 1)
        else:
            # Thick beveled concrete panel and recessed armored face.
            pygame.draw.rect(surface, palette.wall_edge, rect, 2)
            pygame.draw.rect(surface, palette.fixture_dark, rect.inflate(-7, -7), 1)
            pygame.draw.circle(surface, palette.fixture, (rect.x + 4, rect.y + 4), 1)
            pygame.draw.circle(surface, palette.fixture, (rect.right - 5, rect.bottom - 5), 1)

    def _warehouse_floor(
        self, surface: pygame.Surface, rect: pygame.Rect, x: int, y: int, style: EnvironmentStyle
    ) -> None:
        p = style.palette
        # Concrete expansion joints and sparse safety lane marks.
        pygame.draw.line(surface, p.grid, rect.midtop, rect.midbottom, 1)
        if (x + y + style.variant_index) % 6 == 0:
            for offset in range(-rect.height, rect.width, 8):
                start = (rect.x + max(0, offset), rect.bottom - 3 - max(0, -offset))
                end = (min(rect.right, start[0] + 5), max(rect.y, start[1] - 5))
                pygame.draw.line(surface, p.accent_dim, start, end, 2)

    def _office_floor(
        self, surface: pygame.Surface, rect: pygame.Rect, x: int, y: int, style: EnvironmentStyle
    ) -> None:
        p = style.palette
        # Fine carpet tile direction alternates to create restrained texture.
        inset = rect.inflate(-8, -8)
        if (x + y + style.variant_index) % 2:
            pygame.draw.line(surface, p.grid, inset.topleft, inset.bottomright, 1)
        else:
            pygame.draw.line(surface, p.grid, inset.bottomleft, inset.topright, 1)

    def _laboratory_floor(
        self, surface: pygame.Surface, rect: pygame.Rect, x: int, y: int, style: EnvironmentStyle
    ) -> None:
        p = style.palette
        # Clinical resin panels with sealed blue corner joints.
        pygame.draw.line(surface, p.wall_edge, rect.midtop, rect.midbottom, 1)
        pygame.draw.line(surface, p.wall_edge, rect.midleft, rect.midright, 1)
        pygame.draw.circle(surface, p.accent_dim, rect.center, 1)

    def _research_floor(
        self, surface: pygame.Surface, rect: pygame.Rect, x: int, y: int, style: EnvironmentStyle
    ) -> None:
        p = style.palette
        # Technical access floor with short circuit-trace details.
        pygame.draw.rect(surface, p.grid, rect.inflate(-4, -4), 1)
        if (x * 2 + y + style.variant_index) % 5 == 0:
            pygame.draw.line(surface, p.accent_dim, rect.midleft, rect.center, 1)
            pygame.draw.circle(surface, p.accent, rect.center, 1)

    def _training_floor(
        self, surface: pygame.Surface, rect: pygame.Rect, x: int, y: int, style: EnvironmentStyle
    ) -> None:
        p = style.palette
        # Rubberized drill flooring with template-specific lane orientation.
        if style.variant_index == 1:
            start, end = rect.midtop, rect.midbottom
        else:
            start, end = rect.midleft, rect.midright
        if (x + y) % 2 == 0:
            pygame.draw.line(surface, p.accent_dim, start, end, 1)

    def _bunker_floor(
        self, surface: pygame.Surface, rect: pygame.Rect, x: int, y: int, style: EnvironmentStyle
    ) -> None:
        p = style.palette
        # Heavy concrete slabs with inset anchors.
        pygame.draw.rect(surface, p.grid, rect.inflate(-3, -3), 1)
        if (x + 2 * y + style.variant_index) % 4 == 0:
            pygame.draw.circle(surface, p.wall_edge, (rect.x + 5, rect.y + 5), 1)
            pygame.draw.circle(surface, p.wall_edge, (rect.right - 6, rect.bottom - 6), 1)

    def _draw_warehouse_prop(
        self, surface: pygame.Surface, rect: pygame.Rect, x: int, y: int, style: EnvironmentStyle
    ) -> None:
        p = style.palette
        variant = style.variant_index
        rack = (
            (variant == 0 and y % 4 == 1 and x % 3 != 0)
            or (variant == 1 and x % 5 in {1, 2} and y % 3 == 1)
            or (variant == 2 and (x + 2 * y) % 7 in {1, 2})
        )
        if rack:
            bay = rect.inflate(-6, -5)
            pygame.draw.rect(surface, p.fixture_dark, bay)
            pygame.draw.line(surface, p.accent_dim, bay.topleft, bay.bottomleft, 2)
            pygame.draw.line(surface, p.accent_dim, bay.topright, bay.bottomright, 2)
            for offset in (4, bay.height // 2, bay.height - 3):
                pygame.draw.line(
                    surface, p.fixture, (bay.x, bay.y + offset), (bay.right, bay.y + offset), 2
                )
            return
        if (x * 5 + y * 3 + variant) % 23 == 0:
            # Stacked shipping crates / palletized load.
            crate = rect.inflate(-8, -8)
            pygame.draw.rect(surface, p.accent_dim, crate)
            pygame.draw.rect(surface, p.accent, crate, 1)
            pygame.draw.line(surface, p.fixture_dark, crate.topleft, crate.bottomright, 1)
            pygame.draw.line(surface, p.fixture_dark, crate.bottomleft, crate.topright, 1)

    def _draw_office_prop(
        self, surface: pygame.Surface, rect: pygame.Rect, x: int, y: int, style: EnvironmentStyle
    ) -> None:
        p = style.palette
        variant = style.variant_index
        workstation = (
            (variant == 0 and x % 4 in {1, 2} and y % 4 == 1)
            or (variant == 1 and x % 5 == 2 and y % 3 != 0)
            or (variant == 2 and (2 * x + y) % 8 == 2)
        )
        if workstation:
            desk = rect.inflate(-7, -9)
            pygame.draw.rect(surface, p.fixture, desk, border_radius=2)
            pygame.draw.rect(surface, p.fixture_dark, desk, 1, border_radius=2)
            screen = pygame.Rect(desk.centerx - 3, desk.y + 2, 7, 4)
            pygame.draw.rect(surface, p.accent_dim, screen)
            pygame.draw.line(
                surface,
                p.wall_edge,
                (rect.x + 4, rect.y + 4),
                (rect.x + 4, rect.bottom - 4),
                2,
            )
            return
        if (x * 3 + y * 7 + variant) % 31 == 0:
            # A restrained plant symbol doubles as a reception/office landmark.
            pygame.draw.rect(surface, p.fixture_dark, (rect.centerx - 3, rect.centery + 3, 6, 5))
            pygame.draw.circle(surface, p.accent, (rect.centerx, rect.centery), 5)
            pygame.draw.circle(surface, p.accent_dim, (rect.centerx + 3, rect.centery - 3), 3)

    def _draw_laboratory_prop(
        self, surface: pygame.Surface, rect: pygame.Rect, x: int, y: int, style: EnvironmentStyle
    ) -> None:
        p = style.palette
        variant = style.variant_index
        bench = (
            (variant == 0 and y % 4 == 2 and x % 3 == 1)
            or (variant == 1 and x % 5 == 2 and y % 3 in {0, 1})
            or (variant == 2 and (x + y * 3) % 9 in {2, 3})
        )
        if bench:
            top = rect.inflate(-5, -8)
            pygame.draw.rect(surface, p.fixture, top, border_radius=2)
            pygame.draw.rect(surface, p.wall_edge, top, 1, border_radius=2)
            pygame.draw.circle(surface, p.fixture_dark, (top.x + 5, top.centery), 3)
            pygame.draw.circle(surface, p.accent, (top.right - 5, top.centery), 2)
            return
        if (x * 7 + y * 5 + variant) % 29 == 0:
            # Compact chemical / instrument storage cabinet.
            cabinet = rect.inflate(-9, -5)
            pygame.draw.rect(surface, p.fixture_dark, cabinet)
            for offset, color in enumerate((p.accent_dim, p.wall_edge, p.accent)):
                pygame.draw.circle(
                    surface,
                    color,
                    (cabinet.centerx, cabinet.y + 4 + offset * 5),
                    2,
                )

    def _draw_research_prop(
        self, surface: pygame.Surface, rect: pygame.Rect, x: int, y: int, style: EnvironmentStyle
    ) -> None:
        p = style.palette
        variant = style.variant_index
        server = (
            (variant == 0 and x % 4 in {1, 2} and y % 3 == 1)
            or (variant == 1 and y % 5 in {1, 2} and x % 3 == 1)
            or (variant == 2 and (x + y) % 6 == 1)
        )
        if server:
            rack = rect.inflate(-7, -4)
            pygame.draw.rect(surface, p.fixture_dark, rack)
            pygame.draw.rect(surface, p.fixture, rack, 1)
            for offset in range(4, rack.height - 2, 5):
                pygame.draw.line(
                    surface,
                    p.wall_edge,
                    (rack.x + 3, rack.y + offset),
                    (rack.right - 3, rack.y + offset),
                    1,
                )
                led = p.accent if (offset // 5 + x + y) % 2 else p.accent_dim
                pygame.draw.circle(surface, led, (rack.right - 4, rack.y + offset - 1), 1)
            return
        if (x * 5 + y * 7 + variant) % 37 == 0:
            # Observation window with secure frame.
            window = rect.inflate(-4, -9)
            pygame.draw.rect(surface, p.accent_dim, window)
            pygame.draw.rect(surface, p.accent, window, 1)
            pygame.draw.line(surface, p.fixture_dark, window.midtop, window.midbottom, 1)

    def _draw_training_prop(
        self, surface: pygame.Surface, rect: pygame.Rect, x: int, y: int, style: EnvironmentStyle
    ) -> None:
        p = style.palette
        variant = style.variant_index
        barrier = (
            (variant == 0 and y % 4 == 1 and x % 4 in {1, 2})
            or (variant == 1 and x % 5 == 2 and y % 3 == 1)
            or (variant == 2 and (x * 2 + y) % 9 in {1, 2})
        )
        if barrier:
            pygame.draw.line(
                surface,
                p.fixture,
                (rect.x + 5, rect.y + 6),
                (rect.right - 5, rect.bottom - 6),
                4,
            )
            pygame.draw.line(
                surface,
                p.accent,
                (rect.x + 5, rect.bottom - 6),
                (rect.right - 5, rect.y + 6),
                3,
            )
            pygame.draw.line(
                surface,
                p.fixture_dark,
                (rect.x + 4, rect.bottom - 4),
                (rect.x + 10, rect.bottom - 4),
                2,
            )
            pygame.draw.line(
                surface,
                p.fixture_dark,
                (rect.right - 10, rect.bottom - 4),
                (rect.right - 4, rect.bottom - 4),
                2,
            )
            return
        if (x * 7 + y * 3 + variant) % 29 == 0:
            # Practice target; other sparse cells get low-profile cones.
            pygame.draw.circle(
                surface, p.fixture_dark, rect.center, max(5, rect.width // 5)
            )
            pygame.draw.circle(
                surface, p.wall_edge, rect.center, max(4, rect.width // 7), 2
            )
            pygame.draw.circle(surface, p.accent, rect.center, 2)
        elif (x * 3 + y * 5 + variant) % 31 == 0:
            pygame.draw.polygon(
                surface,
                p.accent,
                (
                    (rect.centerx, rect.y + 6),
                    (rect.x + 6, rect.bottom - 6),
                    (rect.right - 6, rect.bottom - 6),
                ),
            )
            pygame.draw.line(
                surface,
                p.fixture_dark,
                (rect.x + 8, rect.centery + 3),
                (rect.right - 8, rect.centery + 3),
                2,
            )

    def _draw_bunker_prop(
        self, surface: pygame.Surface, rect: pygame.Rect, x: int, y: int, style: EnvironmentStyle
    ) -> None:
        p = style.palette
        variant = style.variant_index
        pipe = (
            (variant == 0 and y % 5 == 1 and x % 3 != 0)
            or (variant == 1 and x % 6 == 2 and y % 3 != 0)
            or (variant == 2 and (x + 2 * y) % 10 in {2, 3})
        )
        if pipe:
            if variant == 1:
                start, end = (rect.centerx, rect.y + 2), (rect.centerx, rect.bottom - 2)
            else:
                start, end = (rect.x + 2, rect.centery), (rect.right - 2, rect.centery)
            pygame.draw.line(surface, p.fixture_dark, start, end, 6)
            pygame.draw.line(surface, p.fixture, start, end, 2)
            pygame.draw.circle(surface, p.wall_edge, rect.center, 4, 1)
            return
        if (x * 7 + y * 5 + variant) % 31 == 0:
            # Emergency bulkhead marker / warning luminaire.
            housing = rect.inflate(-9, -7)
            pygame.draw.rect(surface, p.fixture_dark, housing)
            pygame.draw.rect(surface, p.wall_edge, housing, 1)
            pygame.draw.rect(surface, p.accent, housing.inflate(-3, -5))

    def _draw_access_door(
        self,
        surface: pygame.Surface,
        map_rect: pygame.Rect,
        scene: TacticalScene,
        frame: ReplayFrame,
        style: EnvironmentStyle,
    ) -> None:
        door = self._cell_rect(map_rect, *scene.locked_door).inflate(-3, -3)
        status = theme.CYAN if frame.has_keycard else style.palette.accent
        pygame.draw.rect(surface, style.palette.fixture_dark, door, border_radius=2)
        pygame.draw.rect(surface, status, door, 2, border_radius=2)
        pygame.draw.line(surface, style.palette.wall_edge, door.midtop, door.midbottom, 1)
        pygame.draw.circle(surface, status, (door.right - 5, door.centery), 2)

    def _prop_drawer(
        self, family: str
    ) -> Callable[[pygame.Surface, pygame.Rect, int, int, EnvironmentStyle], None]:
        return {
            "warehouse": self._draw_warehouse_prop,
            "office": self._draw_office_prop,
            "laboratory": self._draw_laboratory_prop,
            "research facility": self._draw_research_prop,
            "training facility": self._draw_training_prop,
            "bunker": self._draw_bunker_prop,
        }[family]

    def _cell_rect(self, map_rect: pygame.Rect, x: int, y: int) -> pygame.Rect:
        return pygame.Rect(
            map_rect.x + x * self.tile_size,
            map_rect.y + y * self.tile_size,
            self.tile_size,
            self.tile_size,
        )

    @staticmethod
    def _floor_alternate(x: int, y: int, variant: int) -> bool:
        if variant == 0:
            return (x + y) % 2 == 0
        if variant == 1:
            return x % 3 == 0
        return (x + 2 * y) % 4 == 0
