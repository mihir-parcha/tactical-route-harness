"""Focused Checkpoint 2A tests for offline prompt compilation and variation."""

import pytest

from src.cli import main
from src.generation import generate_scene, validate_scene
from src.prompting import compile_scene_prompt


def test_compact_warehouse_prompt_selects_bounded_configuration() -> None:
    result = compile_scene_prompt(
        "Generate a compact warehouse with a dangerous shortcut and a safer keycard route"
    )
    config = result.selected_config
    assert result.theme == "warehouse"
    assert config.map_size == "compact"
    assert (config.map_width, config.map_height) == (27, 17)
    assert config.short_route_risk == 0.92
    assert config.long_route_risk == 0.05
    assert "size:compact" in result.matched_concepts


def test_difficult_bunker_prompt_increases_guarded_route_risk() -> None:
    result = compile_scene_prompt(
        "Create a difficult bunker with a heavily guarded shortcut"
    )
    config = result.selected_config
    assert result.theme == "bunker"
    assert result.difficulty == "difficult"
    assert config.short_route_risk == 0.98
    assert config.vision_range == 7


@pytest.mark.parametrize("word", ["lab", "laboratory"])
def test_laboratory_synonyms_are_recognized(word: str) -> None:
    result = compile_scene_prompt(f"Create a medium {word}")
    assert result.theme == "laboratory"
    assert "theme:laboratory" in result.matched_concepts


@pytest.mark.parametrize(
    ("phrase", "expected"),
    [("seed 42", 42), ("with seed 7", 7), ("using seed 18", 18)],
)
def test_seed_phrases_are_extracted(phrase: str, expected: int) -> None:
    result = compile_scene_prompt(f"Create a medium office {phrase}")
    assert result.parsed_seed == expected
    assert result.selected_config.seed == expected


def test_cli_seed_overrides_prompt_seed(capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = main(
        [
            "--headless",
            "--prompt",
            "Create a medium laboratory with seed 18",
            "--seed",
            "99",
        ]
    )
    output = capsys.readouterr().out
    assert exit_code == 0
    assert "Seed: 99" in output
    assert "Prompt seed 18 overridden by explicit --seed 99" in output


def test_unknown_prompt_uses_safe_defaults_with_warning() -> None:
    result = compile_scene_prompt("Make something mysterious and unusual")
    assert result.selected_config.map_size == "medium"
    assert result.theme == "training facility"
    assert result.difficulty == "moderate"
    assert result.used_defaults
    assert any(
        "No recognized size or difficulty terms found" in warning
        for warning in result.warnings
    )


def test_empty_prompt_uses_default_checkpoint_configuration() -> None:
    result = compile_scene_prompt("   ")
    assert result.selected_config.seed == 42
    assert result.selected_config.map_width == 31
    assert result.selected_config.map_height == 19
    assert result.warnings == ("Prompt is empty; using default configuration.",)


def test_same_prompt_and_seed_are_deterministic() -> None:
    prompt = "Generate a compact warehouse with a dangerous shortcut"
    first = compile_scene_prompt(prompt, seed_override=12)
    second = compile_scene_prompt(prompt, seed_override=12)
    first_scene = generate_scene(first.selected_config)
    second_scene = generate_scene(second.selected_config)
    assert first == second
    assert first_scene.tile_map.signature() == second_scene.tile_map.signature()
    assert first_scene.guard == second_scene.guard


def test_different_prompts_create_meaningful_configuration_and_map_differences() -> None:
    warehouse = compile_scene_prompt("Create an easy compact warehouse with seed 5")
    laboratory = compile_scene_prompt("Create a difficult large laboratory with seed 5")
    warehouse_scene = generate_scene(warehouse.selected_config)
    laboratory_scene = generate_scene(laboratory.selected_config)
    assert warehouse.selected_config != laboratory.selected_config
    assert warehouse_scene.tile_map.width != laboratory_scene.tile_map.width
    assert warehouse_scene.long_route[1][1] > warehouse_scene.short_route[0][1]
    assert laboratory_scene.long_route[1][1] < laboratory_scene.short_route[0][1]


@pytest.mark.parametrize(
    "prompt",
    [
        "Generate a compact warehouse with a dangerous shortcut and a safer route",
        "Create a difficult bunker with a heavily guarded shortcut",
        "Create a medium lab using seed 18",
        "Design an easy large office with a protected route",
        "Build a moderate research facility with a cautious route",
    ],
)
def test_prompt_generated_scenes_pass_all_validation(prompt: str) -> None:
    result = compile_scene_prompt(prompt)
    report = validate_scene(generate_scene(result.selected_config))
    assert report.is_valid, report.errors

