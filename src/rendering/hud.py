"""Compact status and control HUD kept within the replay window."""

from __future__ import annotations

import pygame

from src.config import SceneConfig
from src.models.results import RunResult
from src.prompting import PromptCompilationResult
from src.models.tactical import TacticalDecision
from src.simulation.replay import ReplayFrame


class HudRenderer:
    def __init__(self) -> None:
        self.title_font = pygame.font.Font(None, 30)
        self.body_font = pygame.font.Font(None, 22)
        self.small_font = pygame.font.Font(None, 19)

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
    ) -> None:
        pygame.draw.rect(surface, (18, 22, 29), rect)
        pygame.draw.line(surface, (74, 84, 99), rect.topleft, rect.bottomleft, 2)
        x = rect.x + 20
        y = rect.y + 18
        surface.blit(self.title_font.render("TACTICAL ROUTE HARNESS", True, (230, 235, 241)), (x, y))
        y += 40
        status_color = (78, 212, 145) if frame.terminal_status == "success" else (233, 197, 87)
        lines = [
            (f"Agent: {result.agent_type}", (215, 221, 229)),
            (f"Step: {frame.index} / {result.steps}", (215, 221, 229)),
            (f"Keycard: {'COLLECTED' if frame.has_keycard else 'needed'}", (244, 209, 83)),
            (f"Detected: {'YES' if frame.detected else 'no'}", (240, 99, 99) if frame.detected else (116, 210, 169)),
            (f"Reward: {frame.reward}", (215, 221, 229)),
            (f"Seed: {result.seed}", (215, 221, 229)),
            (f"Playback: {'PLAY' if playing else 'PAUSED'}", (127, 196, 238)),
            (f"Status: {frame.terminal_status}", status_color),
        ]
        for text, color in lines:
            surface.blit(self.body_font.render(text, True, color), (x, y))
            y += 25

        if prompt_result is not None:
            y += 3
            surface.blit(
                self.small_font.render("Prompt scene", True, (167, 179, 195)),
                (x, y),
            )
            y += 20
            prompt_lines = (
                f"Theme: {config.theme}",
                f"Difficulty: {config.difficulty}",
                f"Map: {config.map_size} ({config.map_width}x{config.map_height})",
                f"Risk short/long: {config.short_route_risk:.2f} / {config.long_route_risk:.2f}",
                f"Defaults used: {'yes' if prompt_result.used_defaults else 'no'}",
            )
            for text in prompt_lines:
                surface.blit(
                    self.small_font.render(text, True, (195, 204, 216)),
                    (x, y),
                )
                y += 19

        if tactical_decision is not None:
            short = tactical_decision.short_route_assessment
            long = tactical_decision.long_route_assessment
            y += 5
            surface.blit(
                self.body_font.render("Tactical Decision", True, (157, 205, 244)),
                (x, y),
            )
            y += 23
            tactical_lines = (
                f"Selected: {tactical_decision.selected_route}",
                f"Scores short/long: {short.tactical_score:.3f} / {long.tactical_score:.3f}",
                f"Lengths short/long: {short.path_length} / {long.path_length}",
                f"Exposure short/long: {short.exposed_tile_count} / {long.exposed_tile_count}",
                f"Margin: {tactical_decision.confidence_margin:.3f}",
            )
            for text in tactical_lines:
                surface.blit(
                    self.small_font.render(text, True, (202, 211, 223)),
                    (x, y),
                )
                y += 19
            y = self._draw_wrapped(
                surface,
                tactical_decision.explanation,
                x,
                y + 2,
                rect.width - 40,
                max_lines=4,
            )

        y += 8
        surface.blit(self.body_font.render("Current event", True, (167, 179, 195)), (x, y))
        y += 24
        y = self._draw_wrapped(surface, frame.current_event, x, y, rect.width - 40)

        y += 14
        if help_visible:
            surface.blit(self.body_font.render("Controls", True, (167, 179, 195)), (x, y))
            y += 24
            controls = (
                "Space   play / pause",
                "Right / N   next step",
                "R   new seed",
                "1 / 2 / 3   shortest / risk / tactical",
                "Tab   switch agent",
                "Enter   rerun",
                "H   hide help",
                "Esc   quit",
            )
            for control in controls:
                if y + 20 > rect.bottom - 8:
                    break
                surface.blit(self.small_font.render(control, True, (190, 199, 211)), (x, y))
                y += 20
        else:
            surface.blit(self.small_font.render("H: show controls", True, (157, 169, 185)), (x, y))

    def _draw_wrapped(
        self,
        surface: pygame.Surface,
        text: str,
        x: int,
        y: int,
        max_width: int,
        max_lines: int = 3,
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
            surface.blit(self.small_font.render(line, True, (216, 222, 230)), (x, y))
            y += 20
        return y
