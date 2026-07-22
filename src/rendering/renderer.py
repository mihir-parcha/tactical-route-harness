"""Professional mission-map rendering for deterministic navigation replays."""

from __future__ import annotations

import pygame

from src.models.results import RunResult
from src.models.scene import TacticalScene
from src.models.tactical import RouteAssessment, TacticalDecision
from src.models.tiles import Point
from src.perception.vision import guard_field_of_view
from src.rendering import theme
from src.rendering.environment_map import EnvironmentMapPainter
from src.rendering.environment_style import EnvironmentStyle
from src.simulation.replay import ReplayFrame


class TacticalRenderer:
    """Draw the mission map, route-comparison animation, and live telemetry."""

    def __init__(self, tile_size: int) -> None:
        self.tile_size = tile_size
        self.environment_painter = EnvironmentMapPainter(tile_size)
        self.heading_font = theme.ui_font(18, bold=True)
        self.label_font = theme.ui_font(12, bold=True)
        self.value_font = theme.ui_font(19, bold=True)
        self.small_font = theme.ui_font(13)
        self.micro_font = theme.ui_font(11, bold=True)

    def draw(
        self,
        surface: pygame.Surface,
        map_rect: pygame.Rect,
        left_panel_rect: pygame.Rect,
        scene: TacticalScene,
        result: RunResult,
        frame: ReplayFrame,
        *,
        tactical_decision: TacticalDecision | None,
        presentation_phase: str,
        phase_progress: float,
        playing: bool,
        playback_speed: float,
        help_visible: bool,
        environment_style: EnvironmentStyle,
    ) -> None:
        self._draw_map_header(
            surface,
            left_panel_rect,
            scene,
            environment_style,
            presentation_phase,
            playing,
        )
        pygame.draw.rect(surface, theme.BORDER, map_rect.inflate(4, 4), 1)
        self._draw_tiles(surface, map_rect, scene, frame, environment_style)
        self._draw_vision(surface, map_rect, scene)
        self._draw_routes(
            surface,
            map_rect,
            scene,
            result,
            frame,
            tactical_decision,
            presentation_phase,
            phase_progress,
        )
        self._draw_objectives(surface, map_rect, scene, frame)
        self._draw_guard(surface, map_rect, scene)
        self._draw_agent(surface, map_rect, frame)
        self._draw_telemetry(
            surface,
            map_rect,
            left_panel_rect,
            result,
            frame,
            presentation_phase,
            playing,
            playback_speed,
            help_visible,
        )

    def _draw_map_header(
        self,
        surface: pygame.Surface,
        left_rect: pygame.Rect,
        scene: TacticalScene,
        environment_style: EnvironmentStyle,
        phase: str,
        playing: bool,
    ) -> None:
        x = left_rect.x + 24
        surface.blit(
            self.heading_font.render("MISSION MAP", True, theme.TEXT),
            (x, left_rect.y + 20),
        )
        subtitle = (
            f"{environment_style.display_name.upper()}  /  "
            f"VARIANT {environment_style.variant_code}: "
            f"{environment_style.variant_name.upper()}  /  GRID "
            f"{scene.tile_map.width} x {scene.tile_map.height}"
        )
        surface.blit(
            self.small_font.render(subtitle, True, theme.TEXT_MUTED),
            (x + 144, left_rect.y + 23),
        )

        phase_label, phase_color = _phase_label(phase, playing)
        label = self.micro_font.render(phase_label, True, phase_color)
        pill = pygame.Rect(
            left_rect.right - label.get_width() - 44,
            left_rect.y + 16,
            label.get_width() + 24,
            26,
        )
        pygame.draw.rect(surface, theme.SURFACE_RAISED, pill, border_radius=13)
        pygame.draw.rect(surface, phase_color, pill, 1, border_radius=13)
        surface.blit(label, (pill.x + 12, pill.y + 6))
        pygame.draw.line(
            surface,
            theme.BORDER_SOFT,
            (left_rect.x + 24, left_rect.y + 54),
            (left_rect.right - 24, left_rect.y + 54),
            1,
        )

    def _draw_tiles(
        self,
        surface: pygame.Surface,
        map_rect: pygame.Rect,
        scene: TacticalScene,
        frame: ReplayFrame,
        environment_style: EnvironmentStyle,
    ) -> None:
        self.environment_painter.draw(
            surface,
            map_rect,
            scene,
            frame,
            environment_style,
        )

    def _draw_vision(
        self, surface: pygame.Surface, map_rect: pygame.Rect, scene: TacticalScene
    ) -> None:
        overlay = pygame.Surface(map_rect.size, pygame.SRCALPHA)
        tile_overlay = pygame.Surface(
            (self.tile_size, self.tile_size), pygame.SRCALPHA
        )
        tile_overlay.fill(theme.VISION_RED)
        for x, y in guard_field_of_view(scene.tile_map, scene.guard):
            overlay.blit(tile_overlay, (x * self.tile_size, y * self.tile_size))
        surface.blit(overlay, map_rect.topleft)

    def _draw_routes(
        self,
        surface: pygame.Surface,
        map_rect: pygame.Rect,
        scene: TacticalScene,
        result: RunResult,
        frame: ReplayFrame,
        decision: TacticalDecision | None,
        phase: str,
        progress: float,
    ) -> None:
        if decision is None:
            self._draw_route(
                surface,
                map_rect,
                scene.short_route,
                theme.ORANGE_DIM,
                2,
            )
            self._draw_route(
                surface,
                map_rect,
                scene.long_route,
                theme.ELECTRIC_BLUE_DIM,
                2,
            )
            self._draw_route(
                surface,
                map_rect,
                result.trajectory,
                theme.ELECTRIC_BLUE,
                5,
            )
            traversed = result.trajectory[: frame.index + 1]
            self._draw_route(surface, map_rect, traversed, theme.CYAN, 7)
            return

        route_a = decision.short_route_assessment
        route_b = decision.long_route_assessment
        selected = route_a if decision.selected_route == "short" else route_b
        alternative = route_b if selected is route_a else route_a

        if phase == "route_a":
            self._draw_route(
                surface,
                map_rect,
                _partial_path(route_a.path, progress),
                theme.ORANGE,
                5,
            )
            self._draw_route_tag(surface, map_rect, scene.short_route, "A", theme.ORANGE)
            return
        if phase == "pause_a":
            self._draw_route(surface, map_rect, route_a.path, theme.ORANGE, 5)
            self._draw_route_tag(surface, map_rect, scene.short_route, "A", theme.ORANGE)
            return
        if phase == "route_b":
            self._draw_route(surface, map_rect, route_a.path, theme.ORANGE_DIM, 3)
            self._draw_route(
                surface,
                map_rect,
                _partial_path(route_b.path, progress),
                theme.ELECTRIC_BLUE_DIM,
                5,
            )
            self._draw_route_tag(surface, map_rect, scene.short_route, "A", theme.ORANGE)
            self._draw_route_tag(
                surface, map_rect, scene.long_route, "B", theme.ELECTRIC_BLUE
            )
            return
        if phase == "pause_b":
            self._draw_route(surface, map_rect, route_a.path, theme.ORANGE_DIM, 3)
            self._draw_route(surface, map_rect, route_b.path, theme.ELECTRIC_BLUE_DIM, 5)
            self._draw_route_tag(surface, map_rect, scene.short_route, "A", theme.ORANGE)
            self._draw_route_tag(
                surface, map_rect, scene.long_route, "B", theme.ELECTRIC_BLUE
            )
            return

        self._draw_route(surface, map_rect, alternative.path, theme.ORANGE, 3)
        selected_width = 5 + (2 if phase == "selected" and progress > 0.45 else 0)
        self._draw_route(
            surface,
            map_rect,
            selected.path,
            theme.ELECTRIC_BLUE,
            selected_width,
        )
        selected_branch = (
            scene.short_route if decision.selected_route == "short" else scene.long_route
        )
        alternative_branch = (
            scene.long_route if decision.selected_route == "short" else scene.short_route
        )
        self._draw_route_tag(surface, map_rect, selected_branch, "SELECTED", theme.ELECTRIC_BLUE)
        self._draw_route_tag(surface, map_rect, alternative_branch, "ALT", theme.ORANGE)
        if phase == "execution":
            traversed = result.trajectory[: frame.index + 1]
            self._draw_route(surface, map_rect, traversed, theme.CYAN, 7)

    def _draw_route(
        self,
        surface: pygame.Surface,
        map_rect: pygame.Rect,
        path: tuple[Point, ...],
        color: tuple[int, int, int],
        width: int,
    ) -> None:
        if len(path) < 2:
            return
        points = [self._center(map_rect, point) for point in path]
        pygame.draw.lines(surface, theme.BACKGROUND, False, points, width + 4)
        pygame.draw.lines(surface, color, False, points, width)

    def _draw_route_tag(
        self,
        surface: pygame.Surface,
        map_rect: pygame.Rect,
        branch: tuple[Point, ...],
        text: str,
        color: tuple[int, int, int],
    ) -> None:
        anchor = self._center(map_rect, branch[len(branch) // 2])
        label = self.micro_font.render(text, True, theme.BACKGROUND)
        tag = pygame.Rect(0, 0, label.get_width() + 12, 20)
        tag.center = (anchor[0], anchor[1] - self.tile_size // 2 - 8)
        pygame.draw.rect(surface, color, tag, border_radius=4)
        surface.blit(label, (tag.x + 6, tag.y + 4))

    def _draw_objectives(
        self,
        surface: pygame.Surface,
        map_rect: pygame.Rect,
        scene: TacticalScene,
        frame: ReplayFrame,
    ) -> None:
        spawn = self._center(map_rect, scene.spawn)
        pygame.draw.circle(surface, theme.CYAN, spawn, max(5, self.tile_size // 5), 2)
        pygame.draw.line(
            surface,
            theme.CYAN,
            (spawn[0] - 5, spawn[1]),
            (spawn[0] + 5, spawn[1]),
            1,
        )
        pygame.draw.line(
            surface,
            theme.CYAN,
            (spawn[0], spawn[1] - 5),
            (spawn[0], spawn[1] + 5),
            1,
        )

        if not frame.has_keycard:
            key_rect = self._cell_rect(map_rect, scene.keycard).inflate(
                -self.tile_size // 2,
                -self.tile_size // 2,
            )
            pygame.draw.rect(surface, theme.GOLD, key_rect, border_radius=2)
            pygame.draw.rect(surface, theme.BACKGROUND, key_rect, 1, border_radius=2)
            chip_y = key_rect.centery
            pygame.draw.line(
                surface,
                theme.BACKGROUND,
                (key_rect.x + 3, chip_y),
                (key_rect.right - 3, chip_y),
                1,
            )

        extraction = self._cell_rect(map_rect, scene.extraction).inflate(-5, -5)
        pygame.draw.rect(surface, theme.CYAN, extraction, 2)
        inset = extraction.inflate(-6, -6)
        pygame.draw.rect(surface, theme.CYAN, inset, 1)

    def _draw_guard(
        self, surface: pygame.Surface, map_rect: pygame.Rect, scene: TacticalScene
    ) -> None:
        center = self._center(map_rect, scene.guard.position)
        radius = max(6, self.tile_size // 3)
        pygame.draw.circle(surface, theme.BACKGROUND, center, radius + 3)
        pygame.draw.circle(surface, theme.GUARD_RED, center, radius)
        pygame.draw.circle(surface, theme.TEXT, center, radius, 1)
        dx, dy = scene.guard.facing.vector
        tip = (center[0] + dx * radius * 2, center[1] + dy * radius * 2)
        pygame.draw.line(surface, theme.GUARD_RED, center, tip, 4)
        marker = self.micro_font.render("G", True, theme.TEXT)
        surface.blit(marker, marker.get_rect(center=center))

    def _draw_agent(
        self, surface: pygame.Surface, map_rect: pygame.Rect, frame: ReplayFrame
    ) -> None:
        center = self._center(map_rect, frame.position)
        color = theme.FAILURE if frame.detected else theme.CYAN
        radius = max(6, self.tile_size // 3)
        pygame.draw.circle(surface, theme.BACKGROUND, center, radius + 4)
        pygame.draw.circle(surface, color, center, radius, 3)
        pygame.draw.circle(surface, color, center, max(2, radius // 3))
        pygame.draw.circle(surface, theme.TEXT, center, radius + 1, 1)

    def _draw_telemetry(
        self,
        surface: pygame.Surface,
        map_rect: pygame.Rect,
        left_rect: pygame.Rect,
        result: RunResult,
        frame: ReplayFrame,
        phase: str,
        playing: bool,
        playback_speed: float,
        help_visible: bool,
    ) -> None:
        y = map_rect.bottom + 22
        gap = 10
        available = left_rect.width - 48
        card_width = (available - gap * 3) // 4
        state = _agent_state(frame, phase, playing)
        mission = _mission_status(frame)
        mission_color = (
            theme.SUCCESS
            if mission == "SUCCESS"
            else theme.FAILURE if mission == "FAILURE" else theme.ELECTRIC_BLUE
        )
        items = (
            ("CURRENT TILE", f"{frame.position[0]:02d}, {frame.position[1]:02d}", theme.TEXT),
            ("SIM TIME", f"{frame.index / playback_speed:05.2f} s", theme.TEXT),
            ("AGENT STATE", state, theme.CYAN if not frame.detected else theme.FAILURE),
            ("MISSION", mission, mission_color),
        )
        for index, (label_text, value_text, value_color) in enumerate(items):
            card = pygame.Rect(
                left_rect.x + 24 + index * (card_width + gap),
                y,
                card_width,
                72,
            )
            pygame.draw.rect(surface, theme.SURFACE, card, border_radius=5)
            pygame.draw.rect(surface, theme.BORDER_SOFT, card, 1, border_radius=5)
            surface.blit(
                self.label_font.render(label_text, True, theme.TEXT_MUTED),
                (card.x + 12, card.y + 11),
            )
            surface.blit(
                self.value_font.render(value_text, True, value_color),
                (card.x + 12, card.y + 34),
            )

        event_y = y + 84
        event_text = f"EVENT  {frame.current_event.upper()}"
        surface.blit(
            self.small_font.render(event_text, True, theme.TEXT_MUTED),
            (left_rect.x + 24, event_y),
        )
        if help_visible:
            controls = (
                "SPACE  PLAY/PAUSE    RIGHT/N  STEP    R  NEW SEED    "
                "1/2/3  AGENT    TAB  CYCLE    ENTER  RERUN    H  HIDE    ESC  EXIT"
            )
        else:
            controls = "H  SHOW CONTROLS"
        control_render = self.micro_font.render(controls, True, theme.TEXT_DIM)
        surface.blit(
            control_render,
            (left_rect.x + 24, min(event_y + 24, left_rect.bottom - 20)),
        )

    def _cell_rect(self, map_rect: pygame.Rect, point: Point) -> pygame.Rect:
        return pygame.Rect(
            map_rect.x + point[0] * self.tile_size,
            map_rect.y + point[1] * self.tile_size,
            self.tile_size,
            self.tile_size,
        )

    def _center(self, map_rect: pygame.Rect, point: Point) -> Point:
        half = self.tile_size // 2
        return (
            map_rect.x + point[0] * self.tile_size + half,
            map_rect.y + point[1] * self.tile_size + half,
        )


def _partial_path(path: tuple[Point, ...], progress: float) -> tuple[Point, ...]:
    if len(path) < 2:
        return path
    visible_count = max(2, 1 + int((len(path) - 1) * max(0.0, min(1.0, progress))))
    return path[:visible_count]


def _phase_label(phase: str, playing: bool) -> tuple[str, tuple[int, int, int]]:
    if not playing and phase != "execution":
        return "ANALYSIS PAUSED", theme.WARNING
    labels = {
        "route_a": ("ANALYZING ROUTE A", theme.ORANGE),
        "pause_a": ("ROUTE A ASSESSED", theme.ORANGE),
        "route_b": ("ANALYZING ROUTE B", theme.ELECTRIC_BLUE),
        "pause_b": ("ROUTE B ASSESSED", theme.ELECTRIC_BLUE),
        "selected": ("DECISION LOCKED", theme.CYAN),
        "execution": ("EXECUTING PLAN", theme.SUCCESS),
    }
    return labels.get(phase, ("SYSTEM READY", theme.TEXT_MUTED))


def _agent_state(frame: ReplayFrame, phase: str, playing: bool) -> str:
    if phase != "execution":
        return "EVALUATING" if playing else "ANALYSIS PAUSED"
    if frame.terminal_status == "success":
        return "EXTRACTED"
    if frame.terminal_status not in {"running", "success"}:
        return "HALTED"
    if not playing:
        return "PAUSED"
    if frame.detected:
        return "DETECTED"
    if frame.has_keycard:
        return "KEYCARD SECURED"
    return "NAVIGATING"


def _mission_status(frame: ReplayFrame) -> str:
    if frame.terminal_status == "success":
        return "SUCCESS"
    if frame.terminal_status != "running":
        return "FAILURE"
    return "ACTIVE"
