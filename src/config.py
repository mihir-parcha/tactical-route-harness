"""Validated configuration for deterministic tactical scenes."""

from __future__ import annotations

from dataclasses import dataclass

from src.errors import ConfigurationError

SUPPORTED_THEMES = frozenset(
    {
        "warehouse",
        "laboratory",
        "bunker",
        "office",
        "training facility",
        "research facility",
    }
)
SUPPORTED_DIFFICULTIES = frozenset({"easy", "moderate", "difficult"})


@dataclass(frozen=True, slots=True)
class SceneConfig:
    """All bounded inputs used to generate and run a tactical scene."""

    seed: int = 42
    map_size: str = "medium"
    theme: str = "training facility"
    difficulty: str = "moderate"
    short_route_length: int = 4
    long_route_length: int = 8
    short_route_risk: float = 0.85
    long_route_risk: float = 0.10
    requires_keycard: bool = True
    guard_count: int = 1
    vision_range: int = 5
    maximum_generation_attempts: int = 5
    maximum_agent_steps: int = 160
    tile_size: int = 32
    map_width: int = 31
    map_height: int = 19

    def __post_init__(self) -> None:
        if isinstance(self.seed, bool) or not isinstance(self.seed, int):
            raise ConfigurationError("seed must be an integer")
        if self.map_size not in {"compact", "medium", "large"}:
            raise ConfigurationError(
                "map_size must be one of: compact, medium, large"
            )
        if self.theme not in SUPPORTED_THEMES:
            supported = ", ".join(sorted(SUPPORTED_THEMES))
            raise ConfigurationError(f"theme must be one of: {supported}")
        if self.difficulty not in SUPPORTED_DIFFICULTIES:
            supported = ", ".join(sorted(SUPPORTED_DIFFICULTIES))
            raise ConfigurationError(f"difficulty must be one of: {supported}")
        if self.guard_count != 1:
            raise ConfigurationError("Checkpoint 1 supports exactly one guard")
        if not self.requires_keycard:
            raise ConfigurationError("Checkpoint 1 requires a keycard")
        if not 2 <= self.short_route_length <= 10:
            raise ConfigurationError("short_route_length must be between 2 and 10")
        if not 3 <= self.long_route_length <= 14:
            raise ConfigurationError("long_route_length must be between 3 and 14")
        if self.long_route_length <= self.short_route_length:
            raise ConfigurationError("long route must be longer than short route")
        for name, value in (
            ("short_route_risk", self.short_route_risk),
            ("long_route_risk", self.long_route_risk),
        ):
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ConfigurationError(f"{name} must be numeric")
            if not 0.0 <= value <= 1.0:
                raise ConfigurationError(f"{name} must be between 0.0 and 1.0")
        if self.short_route_risk <= self.long_route_risk:
            raise ConfigurationError("short route risk must exceed long route risk")
        if not 2 <= self.vision_range <= 10:
            raise ConfigurationError("vision_range must be between 2 and 10")
        if not 1 <= self.maximum_generation_attempts <= 20:
            raise ConfigurationError(
                "maximum_generation_attempts must be between 1 and 20"
            )
        if self.maximum_agent_steps <= 0:
            raise ConfigurationError("maximum_agent_steps must be positive")
        if not 16 <= self.tile_size <= 64:
            raise ConfigurationError("tile_size must be between 16 and 64")
        if not 25 <= self.map_width <= 49:
            raise ConfigurationError("map_width must be between 25 and 49")
        if not 15 <= self.map_height <= 29:
            raise ConfigurationError("map_height must be between 15 and 29")
        if self.map_width % 2 == 0 or self.map_height % 2 == 0:
            raise ConfigurationError("map dimensions must be odd")
