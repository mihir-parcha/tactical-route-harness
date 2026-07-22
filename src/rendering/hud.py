"""Professional analysis dashboard for the autonomous-planning replay."""

from __future__ import annotations

import pygame

from src.config import SceneConfig
from src.models.results import RunResult
from src.models.tactical import RouteAssessment, TacticalDecision
from src.prompting import PromptCompilationResult
from src.rendering import theme
from src.rendering.environment_style import EnvironmentStyle
from src.simulation.replay import ReplayFrame


class HudRenderer:
    """Render mission context, route metrics, and the tactical decision."""

    def __init__(self) -> None:
        self.brand_font = theme.ui_font(23, bold=True)
        self.section_font = theme.ui_font(13, bold=True)
        self.label_font = theme.ui_font(11, bold=True)
        self.body_font = theme.ui_font(15)
        self.body_bold_font = theme.ui_font(15, bold=True)
        self.route_font = theme.ui_font(17, bold=True)
        self.decision_font = theme.ui_font(29, bold=True)
        self.small_font = theme.ui_font(13)
        self.micro_font = theme.ui_font(11, bold=True)

    def draw(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        *,
        result: RunResult,
        frame: ReplayFrame,
        playing: bool,
        help_visible: bool,
        config: SceneConfig,
        prompt_result: PromptCompilationResult | None,
        tactical_decision: TacticalDecision | None,
        presentation_phase: str,
        phase_progress: float,
        environment_style: EnvironmentStyle,
    ) -> None:
        pygame.draw.rect(surface, theme.PANEL, rect)
        pygame.draw.line(surface, theme.BORDER, rect.topleft, rect.bottomleft, 1)
        x = rect.x + 28
        content_width = rect.width - 56
        y = rect.y + 22

        surface.blit(
            self.brand_font.render("AUTONOMOUS PLANNING", True, theme.TEXT),
            (x, y),
        )
        y += 29
        surface.blit(
            self.small_font.render(
                "TACTICAL ROUTE ANALYSIS CONSOLE", True, theme.TEXT_MUTED
            ),
            (x, y),
        )
        mode_label = result.agent_type.upper()
        mode_render = self.micro_font.render(mode_label, True, theme.CYAN)
        mode_rect = pygame.Rect(
            rect.right - mode_render.get_width() - 46,
            rect.y + 25,
            mode_render.get_width() + 20,
            24,
        )
        pygame.draw.rect(surface, theme.SURFACE_RAISED, mode_rect, border_radius=12)
        pygame.draw.rect(surface, theme.CYAN, mode_rect, 1, border_radius=12)
        surface.blit(mode_render, (mode_rect.x + 10, mode_rect.y + 6))
        y += 28

        y = self._section_header(surface, "MISSION", x, y, content_width)
        source = "PROMPT COMPILED" if prompt_result is not None else "DEFAULT CONFIG"
        if prompt_result is not None and prompt_result.used_defaults:
            source = "PROMPT / DEFAULTS APPLIED"
        mission_rows = (
            (
                "ENVIRONMENT",
                f"{environment_style.display_name.upper()}  /  "
                f"VARIANT {environment_style.variant_code}",
            ),
            ("DIFFICULTY", config.difficulty.upper()),
            ("MAP", f"{config.map_size.upper()}  {config.map_width} x {config.map_height}"),
            ("SEED", str(result.seed)),
            ("SOURCE", source),
        )
        for label, value in mission_rows:
            y = self._key_value(surface, x, y, content_width, label, value)
        y += 8

        y = self._section_header(surface, "OBJECTIVE", x, y, content_width)
        y = self._objective_row(
            surface,
            x,
            y,
            content_width,
            "RETRIEVE KEYCARD",
            frame.has_keycard,
            active=not frame.has_keycard,
        )
        y = self._objective_row(
            surface,
            x,
            y,
            content_width,
            "REACH EXTRACTION",
            frame.terminal_status == "success",
            active=frame.has_keycard and frame.terminal_status == "running",
        )
        y += 10

        y = self._section_header(surface, "ROUTE ANALYSIS", x, y, content_width)
        if tactical_decision is not None:
            short = tactical_decision.short_route_assessment
            long = tactical_decision.long_route_assessment
            card_gap = 10
            card_width = (content_width - card_gap) // 2
            route_b_visible = presentation_phase not in {"route_a", "pause_a"}
            selection_visible = presentation_phase in {"selected", "execution"}
            self._route_card(
                surface,
                pygame.Rect(x, y, card_width, 154),
                "ROUTE A",
                "SHORT",
                short,
                visible=True,
                active=presentation_phase in {"route_a", "pause_a"},
                selected=selection_visible
                and tactical_decision.selected_route == "short",
            )
            self._route_card(
                surface,
                pygame.Rect(x + card_width + card_gap, y, card_width, 154),
                "ROUTE B",
                "LONG",
                long,
                visible=route_b_visible,
                active=presentation_phase in {"route_b", "pause_b"},
                selected=selection_visible
                and tactical_decision.selected_route == "long",
            )
            y += 168
        else:
            y = self._analysis_unavailable(
                surface,
                pygame.Rect(x, y, content_width, 94),
                result.agent_type,
            )
            y += 12

        y = self._section_header(surface, "TACTICAL DECISION", x, y, content_width)
        if tactical_decision is not None:
            self._decision_card(
                surface,
                pygame.Rect(x, y, content_width, min(218, rect.bottom - y - 62)),
                tactical_decision,
                presentation_phase,
                phase_progress,
            )
        else:
            self._planner_card(
                surface,
                pygame.Rect(x, y, content_width, min(130, rect.bottom - y - 62)),
                result,
            )

        footer_y = rect.bottom - 38
        pygame.draw.line(
            surface,
            theme.BORDER_SOFT,
            (x, footer_y - 10),
            (rect.right - 28, footer_y - 10),
            1,
        )
        playback = "RUNNING" if playing else "PAUSED"
        footer = f"REPLAY {playback}   |   STEP {frame.index:03d}/{result.steps:03d}"
        surface.blit(
            self.micro_font.render(footer, True, theme.TEXT_DIM),
            (x, footer_y),
        )

    def _section_header(
        self,
        surface: pygame.Surface,
        title: str,
        x: int,
        y: int,
        width: int,
    ) -> int:
        surface.blit(self.section_font.render(title, True, theme.TEXT_MUTED), (x, y))
        text_width = self.section_font.size(title)[0]
        pygame.draw.line(
            surface,
            theme.BORDER_SOFT,
            (x + text_width + 12, y + 8),
            (x + width, y + 8),
            1,
        )
        return y + 27

    def _key_value(
        self,
        surface: pygame.Surface,
        x: int,
        y: int,
        width: int,
        label: str,
        value: str,
    ) -> int:
        surface.blit(self.label_font.render(label, True, theme.TEXT_DIM), (x, y + 2))
        value_render = self.body_bold_font.render(value, True, theme.TEXT)
        surface.blit(value_render, (x + width - value_render.get_width(), y))
        return y + 21

    def _objective_row(
        self,
        surface: pygame.Surface,
        x: int,
        y: int,
        width: int,
        text: str,
        complete: bool,
        *,
        active: bool,
    ) -> int:
        row = pygame.Rect(x, y, width, 30)
        pygame.draw.rect(surface, theme.SURFACE, row, border_radius=4)
        marker = pygame.Rect(row.x + 10, row.y + 9, 12, 12)
        color = theme.SUCCESS if complete else theme.ELECTRIC_BLUE if active else theme.BORDER
        pygame.draw.rect(surface, color, marker, 2, border_radius=2)
        if complete:
            pygame.draw.line(
                surface,
                theme.SUCCESS,
                (marker.x + 3, marker.centery),
                (marker.x + 5, marker.bottom - 3),
                2,
            )
            pygame.draw.line(
                surface,
                theme.SUCCESS,
                (marker.x + 5, marker.bottom - 3),
                (marker.right - 2, marker.y + 2),
                2,
            )
        surface.blit(self.small_font.render(text, True, theme.TEXT), (row.x + 32, row.y + 7))
        status = "COMPLETE" if complete else "ACTIVE" if active else "PENDING"
        status_color = theme.SUCCESS if complete else theme.CYAN if active else theme.TEXT_DIM
        status_render = self.micro_font.render(status, True, status_color)
        surface.blit(status_render, (row.right - status_render.get_width() - 10, row.y + 9))
        return y + 34

    def _route_card(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        route_label: str,
        route_name: str,
        assessment: RouteAssessment,
        *,
        visible: bool,
        active: bool,
        selected: bool,
    ) -> None:
        border_color = (
            theme.ELECTRIC_BLUE
            if selected
            else theme.ORANGE if active else theme.BORDER_SOFT
        )
        pygame.draw.rect(surface, theme.SURFACE, rect, border_radius=6)
        pygame.draw.rect(
            surface,
            border_color,
            rect,
            2 if selected or active else 1,
            border_radius=6,
        )
        title_color = theme.ELECTRIC_BLUE if selected else theme.ORANGE if active else theme.TEXT
        surface.blit(
            self.route_font.render(route_label, True, title_color),
            (rect.x + 12, rect.y + 10),
        )
        name_render = self.micro_font.render(route_name, True, theme.TEXT_MUTED)
        surface.blit(name_render, (rect.right - name_render.get_width() - 12, rect.y + 15))
        if not visible:
            surface.blit(
                self.small_font.render("AWAITING ANALYSIS", True, theme.TEXT_DIM),
                (rect.x + 12, rect.y + 58),
            )
            return
        rows = (
            ("DISTANCE", str(assessment.path_length)),
            (
                "EXPOSURE",
                f"{assessment.exposed_tile_count}  ({assessment.exposure_ratio * 100:.0f}%)",
            ),
            ("RISK", f"{assessment.cumulative_risk:.2f}"),
            ("GUARD PROX.", f"{assessment.minimum_guard_distance} tiles"),
            ("SCORE", f"{assessment.tactical_score:.3f}"),
        )
        y = rect.y + 42
        for label, value in rows:
            surface.blit(self.label_font.render(label, True, theme.TEXT_DIM), (rect.x + 12, y))
            value_render = self.small_font.render(value, True, theme.TEXT)
            surface.blit(value_render, (rect.right - value_render.get_width() - 12, y - 1))
            y += 20

    def _decision_card(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        decision: TacticalDecision,
        phase: str,
        progress: float,
    ) -> None:
        selection_visible = phase in {"selected", "execution"}
        border = theme.ELECTRIC_BLUE if selection_visible else theme.BORDER
        pygame.draw.rect(surface, theme.SURFACE_RAISED, rect, border_radius=7)
        pygame.draw.rect(surface, border, rect, 2 if selection_visible else 1, border_radius=7)
        x = rect.x + 16
        y = rect.y + 14
        if not selection_visible:
            surface.blit(
                self.label_font.render("DECISION ENGINE", True, theme.TEXT_MUTED),
                (x, y),
            )
            y += 28
            surface.blit(
                self.decision_font.render("EVALUATING", True, theme.TEXT),
                (x, y),
            )
            y += 42
            stage_text = {
                "route_a": "Tracing Route A geometry",
                "pause_a": "Route A metrics captured",
                "route_b": "Tracing Route B geometry",
                "pause_b": "Comparing normalized scores",
            }.get(phase, "Comparing candidate routes")
            surface.blit(self.body_font.render(stage_text, True, theme.TEXT_MUTED), (x, y))
            bar = pygame.Rect(x, y + 30, rect.width - 32, 5)
            pygame.draw.rect(surface, theme.BORDER_SOFT, bar, border_radius=3)
            fill = bar.copy()
            fill.width = max(4, int(bar.width * max(0.0, min(1.0, progress))))
            pygame.draw.rect(surface, theme.ELECTRIC_BLUE, fill, border_radius=3)
            return

        selected_name = decision.selected_route.upper()
        selected_assessment = (
            decision.short_route_assessment
            if decision.selected_route == "short"
            else decision.long_route_assessment
        )
        surface.blit(
            self.label_font.render("SELECTED ROUTE", True, theme.TEXT_MUTED),
            (x, y),
        )
        y += 22
        surface.blit(
            self.decision_font.render(selected_name, True, theme.ELECTRIC_BLUE),
            (x, y),
        )
        score_text = f"SCORE {selected_assessment.tactical_score:.3f}"
        score_render = self.micro_font.render(score_text, True, theme.CYAN)
        surface.blit(
            score_render,
            (rect.right - score_render.get_width() - 16, y + 12),
        )
        y += 42
        margin = f"CONFIDENCE MARGIN  {decision.confidence_margin:.3f}"
        surface.blit(self.micro_font.render(margin, True, theme.TEXT_MUTED), (x, y))
        y += 24
        self._draw_wrapped(
            surface,
            decision.explanation,
            x,
            y,
            rect.width - 32,
            max_lines=5,
            color=theme.TEXT,
        )

    def _analysis_unavailable(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        agent_name: str,
    ) -> int:
        pygame.draw.rect(surface, theme.SURFACE, rect, border_radius=6)
        pygame.draw.rect(surface, theme.BORDER_SOFT, rect, 1, border_radius=6)
        surface.blit(
            self.body_bold_font.render(
                f"{agent_name.upper()} PLANNER ACTIVE", True, theme.TEXT
            ),
            (rect.x + 14, rect.y + 15),
        )
        surface.blit(
            self.small_font.render(
                "Switch to tactical mode for complete", True, theme.TEXT_MUTED
            ),
            (rect.x + 14, rect.y + 43),
        )
        surface.blit(
            self.small_font.render(
                "Route A / Route B assessment metrics.", True, theme.TEXT_MUTED
            ),
            (rect.x + 14, rect.y + 62),
        )
        return rect.bottom

    def _planner_card(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        result: RunResult,
    ) -> None:
        pygame.draw.rect(surface, theme.SURFACE_RAISED, rect, border_radius=7)
        pygame.draw.rect(surface, theme.BORDER, rect, 1, border_radius=7)
        x = rect.x + 16
        surface.blit(
            self.label_font.render("ACTIVE STRATEGY", True, theme.TEXT_MUTED),
            (x, rect.y + 16),
        )
        surface.blit(
            self.route_font.render(result.agent_type.upper(), True, theme.ELECTRIC_BLUE),
            (x, rect.y + 43),
        )
        description = (
            "Minimum movement-distance plan."
            if result.agent_type == "shortest"
            else "Risk-weighted A* navigation plan."
        )
        surface.blit(
            self.small_font.render(description, True, theme.TEXT_MUTED),
            (x, rect.y + 76),
        )

    def _draw_wrapped(
        self,
        surface: pygame.Surface,
        text: str,
        x: int,
        y: int,
        max_width: int,
        *,
        max_lines: int,
        color: tuple[int, int, int],
    ) -> int:
        words = text.split()
        lines: list[str] = []
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if current and self.small_font.size(candidate)[0] > max_width:
                lines.append(current)
                current = word
            else:
                current = candidate
        if current:
            lines.append(current)
        for line in lines[:max_lines]:
            surface.blit(self.small_font.render(line, True, color), (x, y))
            y += 19
        return y
