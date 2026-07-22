"""Interactive replay controller for completed deterministic headless runs."""

from __future__ import annotations

from dataclasses import replace

import pygame

from src.agents import RiskAwareAgent, ShortestPathAgent, TacticalAgent
from src.config import SceneConfig
from src.errors import RenderingError
from src.generation import generate_scene
from src.rendering.environment_style import resolve_environment_style
from src.rendering.hud import HudRenderer
from src.rendering.renderer import TacticalRenderer
from src.rendering import theme
from src.prompting import PromptCompilationResult
from src.models.tactical import TacticalDecision
from src.simulation import SimulationEngine, build_replay_frames


class PygameReplayApp:
    _PRESENTATION_PHASES = (
        ("route_a", 1.15),
        ("pause_a", 0.65),
        ("route_b", 1.15),
        ("pause_b", 0.65),
        ("selected", 1.10),
    )
    _PRESENTATION_DURATION = sum(duration for _, duration in _PRESENTATION_PHASES)

    def __init__(
        self,
        config: SceneConfig,
        agent_type: str,
        *,
        playback_speed: float = 6.0,
        max_frames: int | None = None,
        prompt_result: PromptCompilationResult | None = None,
    ) -> None:
        self.config = config
        self.agent_type = agent_type
        self.playback_speed = playback_speed
        self.max_frames = max_frames
        self.prompt_result = prompt_result
        self.tactical_decision: TacticalDecision | None = None
        self.scene = generate_scene(config)
        self.result = self._run_selected_agent()
        self.frames = build_replay_frames(self.scene, self.result)
        self.frame_index = 0
        self.playing = True
        self.help_visible = True
        self._playback_accumulator = 0.0
        self._presentation_elapsed = 0.0

    def run(self) -> None:
        """Open the window and replay until Escape or the window close button."""

        try:
            pygame.init()
            if not pygame.font.get_init():
                pygame.font.init()
            left_width, screen_height, hud_width = self._layout_dimensions()
            screen = pygame.display.set_mode((left_width + hud_width, screen_height))
            pygame.display.set_caption(
                "Tactical Route Harness | Autonomous Planning Console"
            )
        except pygame.error as exc:
            pygame.quit()
            raise RenderingError(f"Pygame initialization failed: {exc}") from exc

        clock = pygame.time.Clock()
        renderer = TacticalRenderer(self._display_tile_size())
        hud = HudRenderer()
        running = True
        rendered_frames = 0
        try:
            while running:
                elapsed = clock.tick(60) / 1000.0
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False
                    elif event.type == pygame.KEYDOWN:
                        running = self._handle_key(event.key)
                left_width, screen_height, hud_width = self._layout_dimensions()
                desired_size = (left_width + hud_width, screen_height)
                if screen.get_size() != desired_size:
                    screen = pygame.display.set_mode(desired_size)
                self._advance_presentation(elapsed)
                presentation_phase, phase_progress = self._presentation_state()
                if presentation_phase == "execution":
                    self._advance_playback(elapsed)
                environment_style = resolve_environment_style(
                    self.config.theme,
                    self.config.seed,
                    self.prompt_result.original_prompt if self.prompt_result else None,
                )
                screen.fill(theme.BACKGROUND)
                frame = self.frames[self.frame_index]
                left_rect = pygame.Rect(0, 0, left_width, screen_height)
                map_rect = pygame.Rect(
                    24,
                    72,
                    self.config.map_width * renderer.tile_size,
                    self.config.map_height * renderer.tile_size,
                )
                renderer.draw(
                    screen,
                    map_rect,
                    left_rect,
                    self.scene,
                    self.result,
                    frame,
                    tactical_decision=self.tactical_decision,
                    presentation_phase=presentation_phase,
                    phase_progress=phase_progress,
                    playing=self.playing,
                    playback_speed=self.playback_speed,
                    help_visible=self.help_visible,
                    environment_style=environment_style,
                )
                hud.draw(
                    screen,
                    pygame.Rect(left_width, 0, hud_width, screen_height),
                    result=self.result,
                    frame=frame,
                    playing=self.playing,
                    help_visible=self.help_visible,
                    config=self.config,
                    prompt_result=self.prompt_result,
                    tactical_decision=self.tactical_decision,
                    presentation_phase=presentation_phase,
                    phase_progress=phase_progress,
                    environment_style=environment_style,
                )
                pygame.display.flip()
                rendered_frames += 1
                if self.max_frames is not None and rendered_frames >= self.max_frames:
                    running = False
        except pygame.error as exc:
            raise RenderingError(f"Pygame replay failed: {exc}") from exc
        finally:
            pygame.quit()

    def _handle_key(self, key: int) -> bool:
        if key == pygame.K_ESCAPE:
            return False
        if key == pygame.K_SPACE:
            self.playing = not self.playing
        elif key in {pygame.K_RIGHT, pygame.K_n}:
            self.playing = False
            self._presentation_elapsed = self._PRESENTATION_DURATION
            self.frame_index = min(self.frame_index + 1, len(self.frames) - 1)
        elif key == pygame.K_r:
            self.config = replace(self.config, seed=self.config.seed + 1)
            self.scene = generate_scene(self.config)
            self._reset_run()
        elif key == pygame.K_1:
            self.agent_type = "shortest"
            self._reset_run()
        elif key == pygame.K_2:
            self.agent_type = "risk"
            self._reset_run()
        elif key == pygame.K_3:
            self.agent_type = "tactical"
            self._reset_run()
        elif key == pygame.K_TAB:
            agents = ("shortest", "risk", "tactical")
            self.agent_type = agents[(agents.index(self.agent_type) + 1) % len(agents)]
            self._reset_run()
        elif key == pygame.K_RETURN:
            self._reset_run()
        elif key == pygame.K_h:
            self.help_visible = not self.help_visible
        return True

    def _advance_playback(self, elapsed: float) -> None:
        if not self.playing or self.frame_index >= len(self.frames) - 1:
            if self.frame_index >= len(self.frames) - 1:
                self.playing = False
            return
        self._playback_accumulator += elapsed
        seconds_per_step = 1.0 / self.playback_speed
        while self._playback_accumulator >= seconds_per_step:
            self._playback_accumulator -= seconds_per_step
            self.frame_index = min(self.frame_index + 1, len(self.frames) - 1)
            if self.frame_index >= len(self.frames) - 1:
                self.playing = False
                break

    def _run_selected_agent(self):
        if self.agent_type == "shortest":
            planner = ShortestPathAgent()
        elif self.agent_type == "risk":
            planner = RiskAwareAgent()
        else:
            planner = TacticalAgent()
        result = SimulationEngine(self.scene).run(planner)
        self.tactical_decision = (
            planner.last_decision if isinstance(planner, TacticalAgent) else None
        )
        return result

    def _reset_run(self) -> None:
        self.result = self._run_selected_agent()
        self.frames = build_replay_frames(self.scene, self.result)
        self.frame_index = 0
        self.playing = True
        self._playback_accumulator = 0.0
        self._presentation_elapsed = 0.0

    def _layout_dimensions(self) -> tuple[int, int, int]:
        tile_size = self._display_tile_size()
        map_width = self.config.map_width * tile_size
        map_height = self.config.map_height * tile_size
        left_width = map_width + 48
        dashboard_width = max(500, round(left_width * 0.54))
        screen_height = max(900, map_height + 230)
        return left_width, screen_height, dashboard_width

    def _display_tile_size(self) -> int:
        """Keep the map readable while fitting the 65/35 desktop layout."""

        return min(
            self.config.tile_size,
            max(22, 1024 // self.config.map_width),
        )

    def _advance_presentation(self, elapsed: float) -> None:
        if self.tactical_decision is None or not self.playing:
            return
        self._presentation_elapsed = min(
            self._PRESENTATION_DURATION,
            self._presentation_elapsed + elapsed,
        )

    def _presentation_state(self) -> tuple[str, float]:
        if self.tactical_decision is None:
            return "execution", 1.0
        elapsed = self._presentation_elapsed
        for phase, duration in self._PRESENTATION_PHASES:
            if elapsed < duration:
                return phase, elapsed / duration
            elapsed -= duration
        return "execution", 1.0
