"""Interactive replay controller for completed deterministic headless runs."""

from __future__ import annotations

from dataclasses import replace

import pygame

from src.agents import RiskAwareAgent, ShortestPathAgent
from src.config import SceneConfig
from src.errors import RenderingError
from src.generation import generate_scene
from src.rendering.hud import HudRenderer
from src.rendering.renderer import TacticalRenderer
from src.prompting import PromptCompilationResult
from src.simulation import SimulationEngine, build_replay_frames


class PygameReplayApp:
    HUD_WIDTH = 340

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
        self.scene = generate_scene(config)
        self.result = self._run_selected_agent()
        self.frames = build_replay_frames(self.scene, self.result)
        self.frame_index = 0
        self.playing = True
        self.help_visible = True
        self._playback_accumulator = 0.0

    def run(self) -> None:
        """Open the window and replay until Escape or the window close button."""

        try:
            pygame.init()
            if not pygame.font.get_init():
                pygame.font.init()
            map_width = self.config.map_width * self.config.tile_size
            map_height = self.config.map_height * self.config.tile_size
            screen_height = max(map_height, 680) if self.prompt_result else map_height
            screen = pygame.display.set_mode((map_width + self.HUD_WIDTH, screen_height))
            pygame.display.set_caption("Tactical Route Harness")
        except pygame.error as exc:
            pygame.quit()
            raise RenderingError(f"Pygame initialization failed: {exc}") from exc

        clock = pygame.time.Clock()
        renderer = TacticalRenderer(self.config.tile_size)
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
                self._advance_playback(elapsed)
                screen.fill((10, 13, 18))
                frame = self.frames[self.frame_index]
                renderer.draw(screen, self.scene, self.result, frame)
                hud.draw(
                    screen,
                    pygame.Rect(map_width, 0, self.HUD_WIDTH, screen_height),
                    result=self.result,
                    frame=frame,
                    playing=self.playing,
                    help_visible=self.help_visible,
                    config=self.config,
                    prompt_result=self.prompt_result,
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
        elif key == pygame.K_TAB:
            self.agent_type = "risk" if self.agent_type == "shortest" else "shortest"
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
        planner = ShortestPathAgent() if self.agent_type == "shortest" else RiskAwareAgent()
        return SimulationEngine(self.scene).run(planner)

    def _reset_run(self) -> None:
        self.result = self._run_selected_agent()
        self.frames = build_replay_frames(self.scene, self.result)
        self.frame_index = 0
        self.playing = True
        self._playback_accumulator = 0.0
