"""Bounded local keyword compiler for deterministic scene prompts."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Any

from src.config import SceneConfig

_DEFAULT_SEED = 42
_DEFAULT_SIZE = "medium"
_DEFAULT_THEME = "training facility"
_DEFAULT_DIFFICULTY = "moderate"

_SIZE_PATTERNS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("compact", (r"\bcompact\b", r"\bsmall\b")),
    ("medium", (r"\bmedium\b",)),
    ("large", (r"\blarge\b",)),
)
_THEME_PATTERNS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "research facility",
        (
            r"\bresearch\s+facility\b",
            r"\bdata\s+center\b",
            r"\bai\s+lab\b",
            r"\btech\s+campus\b",
            r"\bsecure\s+facility\b",
        ),
    ),
    (
        "training facility",
        (
            r"\btraining\s+facility\b",
            r"\bobstacle\s+course\b",
            r"\bdrill\s+ground\b",
            r"\bcombat\s+range\b",
        ),
    ),
    (
        "warehouse",
        (
            r"\bwarehouse\b",
            r"\bfactory\b",
            r"\bdistribution\s+center\b",
            r"\bstorage\s+depot\b",
        ),
    ),
    (
        "laboratory",
        (
            r"\blaboratory\b",
            r"\bhospital\b",
            r"\bmedical\s+center\b",
            r"\bclinic\b",
            r"\bbiotech\s+lab\b",
            r"\blab\b",
        ),
    ),
    (
        "bunker",
        (
            r"\bbunker\b",
            r"\bmilitary\s+base\b",
            r"\bfallout\s+shelter\b",
            r"\bcommand\s+center\b",
            r"\bunderground\s+base\b",
        ),
    ),
    (
        "office",
        (
            r"\boffice\b",
            r"\bcorporate\s+hq\b",
            r"\bbusiness\s+office\b",
            r"\bworkspace\b",
        ),
    ),
)
_DIFFICULTY_PATTERNS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("easy", (r"\beasy\b",)),
    ("moderate", (r"\bmoderate\b",)),
    ("difficult", (r"\bdifficult\b", r"\bhard\b")),
)
_SHORT_RISK_PATTERNS: tuple[tuple[str, float, int], ...] = (
    ("heavily guarded shortcut", 0.98, 7),
    ("highly exposed", 0.98, 7),
    ("dangerous shortcut", 0.92, 6),
    ("exposed shortcut", 0.90, 6),
    ("risky short route", 0.90, 6),
)
_LONG_SAFE_PHRASES = (
    "safer keycard route",
    "safer route",
    "protected route",
    "long safe route",
    "cautious route",
)
_SEED_PATTERN = re.compile(
    r"\b(?:(?:with|using)\s+)?seed\s*(?:[:=#-]\s*)?(-?\d+)\b",
    re.IGNORECASE,
)

_SIZE_PRESETS: dict[str, dict[str, int]] = {
    "compact": {
        "map_width": 27,
        "map_height": 17,
        "short_route_length": 3,
        "long_route_length": 7,
    },
    "medium": {
        "map_width": 31,
        "map_height": 19,
        "short_route_length": 4,
        "long_route_length": 8,
    },
    "large": {
        "map_width": 39,
        "map_height": 23,
        "short_route_length": 6,
        "long_route_length": 11,
    },
}
_DIFFICULTY_PRESETS: dict[str, dict[str, float | int]] = {
    "easy": {"short_route_risk": 0.65, "long_route_risk": 0.10, "vision_range": 4},
    "moderate": {"short_route_risk": 0.85, "long_route_risk": 0.10, "vision_range": 5},
    "difficult": {"short_route_risk": 0.95, "long_route_risk": 0.15, "vision_range": 7},
}


@dataclass(frozen=True, slots=True)
class PromptCompilationResult:
    """Typed explanation of how local prompt text became a SceneConfig."""

    original_prompt: str
    normalized_prompt: str
    theme: str
    difficulty: str
    parsed_seed: int | None
    selected_config: SceneConfig
    matched_concepts: tuple[str, ...]
    warnings: tuple[str, ...]
    used_defaults: bool

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["selected_config"] = asdict(self.selected_config)
        return result


def compile_scene_prompt(
    prompt: str | None, *, seed_override: int | None = None
) -> PromptCompilationResult:
    """Compile plain English locally; unknown text safely falls back to defaults."""

    original = prompt or ""
    normalized = " ".join(original.lower().strip().split())
    matched: list[str] = []
    warnings: list[str] = []

    map_size = _match_category(normalized, _SIZE_PATTERNS)
    theme = _match_category(normalized, _THEME_PATTERNS)
    difficulty = _match_category(normalized, _DIFFICULTY_PATTERNS)
    used_defaults = not normalized or any(
        value is None for value in (map_size, theme, difficulty)
    )

    if map_size:
        matched.append(f"size:{map_size}")
    if theme:
        matched.append(f"theme:{theme}")
    if difficulty:
        matched.append(f"difficulty:{difficulty}")

    if not normalized:
        warnings.append("Prompt is empty; using default configuration.")
    elif map_size is None and difficulty is None:
        warnings.append(
            "No recognized size or difficulty terms found; using default configuration."
        )
    else:
        if map_size is None:
            warnings.append("No recognized size term found; using medium map size.")
        if difficulty is None:
            warnings.append("No recognized difficulty term found; using moderate difficulty.")
    if normalized and theme is None:
        warnings.append(
            "No recognized theme term found; using training facility theme."
        )

    map_size = map_size or _DEFAULT_SIZE
    theme = theme or _DEFAULT_THEME
    difficulty = difficulty or _DEFAULT_DIFFICULTY

    seed_match = _SEED_PATTERN.search(normalized)
    parsed_seed = int(seed_match.group(1)) if seed_match else None
    if parsed_seed is not None:
        matched.append(f"seed:{parsed_seed}")
    effective_seed = (
        seed_override
        if seed_override is not None
        else parsed_seed if parsed_seed is not None else _DEFAULT_SEED
    )
    if seed_override is not None:
        matched.append(f"seed_override:{seed_override}")
        if parsed_seed is not None and parsed_seed != seed_override:
            warnings.append(
                f"Prompt seed {parsed_seed} overridden by explicit --seed {seed_override}."
            )

    config_values: dict[str, Any] = {
        "seed": effective_seed,
        "map_size": map_size,
        "theme": theme,
        "difficulty": difficulty,
        **_SIZE_PRESETS[map_size],
        **_DIFFICULTY_PRESETS[difficulty],
    }

    for phrase, risk, minimum_vision in _SHORT_RISK_PATTERNS:
        if phrase in normalized:
            config_values["short_route_risk"] = risk
            config_values["vision_range"] = max(
                int(config_values["vision_range"]), minimum_vision
            )
            matched.append(f"short_risk:{phrase}")
            break
    for phrase in _LONG_SAFE_PHRASES:
        if phrase in normalized:
            config_values["long_route_risk"] = 0.05
            matched.append(f"long_route:{phrase}")
            break

    config = SceneConfig(**config_values)
    return PromptCompilationResult(
        original_prompt=original,
        normalized_prompt=normalized,
        theme=theme,
        difficulty=difficulty,
        parsed_seed=parsed_seed,
        selected_config=config,
        matched_concepts=tuple(matched),
        warnings=tuple(warnings),
        used_defaults=used_defaults,
    )


def _match_category(
    normalized: str,
    patterns: tuple[tuple[str, tuple[str, ...]], ...],
) -> str | None:
    for label, expressions in patterns:
        if any(re.search(expression, normalized) for expression in expressions):
            return label
    return None
