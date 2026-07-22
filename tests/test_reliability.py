"""Submission gate: a representative deterministic seed range must all validate."""

import pytest

from src.config import SceneConfig
from src.generation import generate_scene, validate_scene


@pytest.mark.parametrize("seed", range(25))
def test_generated_seed_satisfies_all_invariants(seed: int) -> None:
    scene = generate_scene(SceneConfig(seed=seed))
    report = validate_scene(scene)
    assert report.is_valid, f"seed {seed}: {report.errors}"
    assert report.metrics["completion_possible"] is True
    assert report.metrics["short_visible_tiles"] > report.metrics["long_visible_tiles"]

