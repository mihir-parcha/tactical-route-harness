"""Bounded deterministic generation with validation and retry diagnostics."""

from __future__ import annotations

from src.config import SceneConfig
from src.errors import GenerationError
from src.generation.composer import compose_scene
from src.generation.semantic_graph import build_semantic_graph
from src.generation.validator import validate_scene
from src.models.scene import TacticalScene


def generate_scene(config: SceneConfig | None = None) -> TacticalScene:
    """Generate the first valid scene or raise after the configured retry limit."""

    config = config or SceneConfig()
    graph = build_semantic_graph(config)
    attempt_errors: list[str] = []
    for attempt in range(config.maximum_generation_attempts):
        attempt_seed = config.seed + (attempt * 104_729)
        scene = compose_scene(
            config,
            graph,
            attempt_seed=attempt_seed,
            generation_attempts=attempt + 1,
        )
        report = validate_scene(scene)
        if report.is_valid:
            return scene
        attempt_errors.append(f"attempt {attempt + 1} (seed {attempt_seed}): {report.summary()}")
    raise GenerationError(
        "scene generation failed after "
        f"{config.maximum_generation_attempts} attempts: "
        + " | ".join(attempt_errors)
    )

