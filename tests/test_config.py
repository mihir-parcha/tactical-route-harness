"""Scene configuration bounds are explicit and fail with readable errors."""

import pytest

from src.config import SceneConfig
from src.errors import ConfigurationError


def test_valid_config_is_accepted() -> None:
    config = SceneConfig(seed=7, short_route_length=3, long_route_length=7)
    assert config.seed == 7


def test_invalid_route_lengths_are_rejected() -> None:
    with pytest.raises(ConfigurationError, match="long route must be longer"):
        SceneConfig(short_route_length=6, long_route_length=6)


@pytest.mark.parametrize("risk", [-0.01, 1.01])
def test_invalid_risk_is_rejected(risk: float) -> None:
    with pytest.raises(ConfigurationError, match="must be between"):
        SceneConfig(short_route_risk=risk)


def test_checkpoint_requires_exactly_one_guard_and_keycard() -> None:
    with pytest.raises(ConfigurationError, match="exactly one guard"):
        SceneConfig(guard_count=2)
    with pytest.raises(ConfigurationError, match="requires a keycard"):
        SceneConfig(requires_keycard=False)


def test_theme_and_difficulty_labels_are_validated() -> None:
    with pytest.raises(ConfigurationError, match="theme must be one of"):
        SceneConfig(theme="spaceship")
    with pytest.raises(ConfigurationError, match="difficulty must be one of"):
        SceneConfig(difficulty="impossible")
