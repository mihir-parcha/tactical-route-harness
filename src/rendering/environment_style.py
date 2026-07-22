"""Rendering-only environment profiles for the tactical mission map.

The scene generator remains the sole source of collision and navigation data.
This module translates its canonical theme (and, for presentation only, a small
set of prompt aliases) into deterministic colors and decorative templates.
"""

from __future__ import annotations

from dataclasses import dataclass
import re

Color = tuple[int, int, int]

SUPPORTED_VISUAL_FAMILIES = (
    "warehouse",
    "office",
    "laboratory",
    "research facility",
    "training facility",
    "bunker",
)


@dataclass(frozen=True, slots=True)
class EnvironmentPalette:
    """Muted colors used by one environment family."""

    field: Color
    floor: Color
    floor_alt: Color
    wall: Color
    wall_edge: Color
    fixture: Color
    fixture_dark: Color
    accent: Color
    accent_dim: Color
    grid: Color


@dataclass(frozen=True, slots=True)
class EnvironmentStyle:
    """Resolved visual profile selected independently of scene generation."""

    family: str
    display_name: str
    variant_index: int
    variant_code: str
    variant_name: str
    palette: EnvironmentPalette


_FAMILY_METADATA: dict[
    str, tuple[str, tuple[str, str, str], EnvironmentPalette]
] = {
    "warehouse": (
        "Warehouse",
        ("Parallel Storage", "High-Bay Logistics", "Cross-Dock Staging"),
        EnvironmentPalette(
            field=(29, 35, 39),
            floor=(116, 119, 119),
            floor_alt=(105, 109, 110),
            wall=(43, 51, 57),
            wall_edge=(76, 86, 93),
            fixture=(73, 83, 91),
            fixture_dark=(35, 42, 47),
            accent=(176, 113, 52),
            accent_dim=(112, 78, 47),
            grid=(71, 77, 80),
        ),
    ),
    "office": (
        "Office",
        ("Open Workfloor", "Executive Core", "Client Services"),
        EnvironmentPalette(
            field=(32, 37, 42),
            floor=(119, 125, 129),
            floor_alt=(106, 114, 120),
            wall=(61, 68, 74),
            wall_edge=(100, 109, 115),
            fixture=(77, 87, 94),
            fixture_dark=(39, 46, 52),
            accent=(91, 126, 119),
            accent_dim=(61, 88, 84),
            grid=(73, 80, 85),
        ),
    ),
    "laboratory": (
        "Laboratory",
        ("Analytical Suite", "Containment Wing", "Instrument Gallery"),
        EnvironmentPalette(
            field=(34, 41, 46),
            floor=(153, 159, 161),
            floor_alt=(139, 148, 152),
            wall=(71, 82, 88),
            wall_edge=(119, 132, 137),
            fixture=(100, 113, 119),
            fixture_dark=(46, 57, 63),
            accent=(68, 124, 148),
            accent_dim=(52, 88, 104),
            grid=(94, 102, 105),
        ),
    ),
    "research facility": (
        "Research Facility",
        ("Secure Compute", "Observation Sector", "Access-Control Core"),
        EnvironmentPalette(
            field=(25, 33, 42),
            floor=(105, 116, 124),
            floor_alt=(91, 103, 113),
            wall=(36, 48, 59),
            wall_edge=(73, 91, 105),
            fixture=(57, 72, 85),
            fixture_dark=(27, 37, 46),
            accent=(55, 130, 146),
            accent_dim=(42, 85, 98),
            grid=(57, 69, 78),
        ),
    ),
    "training facility": (
        "Training Facility",
        ("Mobility Lanes", "Barrier Course", "Engagement Range"),
        EnvironmentPalette(
            field=(34, 38, 36),
            floor=(115, 119, 114),
            floor_alt=(101, 107, 103),
            wall=(57, 62, 58),
            wall_edge=(89, 95, 89),
            fixture=(78, 84, 78),
            fixture_dark=(40, 44, 41),
            accent=(162, 116, 65),
            accent_dim=(101, 79, 53),
            grid=(73, 78, 74),
        ),
    ),
    "bunker": (
        "Bunker",
        ("Command Spine", "Hardened Shelter", "Armored Transit"),
        EnvironmentPalette(
            field=(29, 31, 31),
            floor=(105, 106, 102),
            floor_alt=(92, 94, 92),
            wall=(48, 51, 51),
            wall_edge=(81, 84, 82),
            fixture=(69, 72, 70),
            fixture_dark=(34, 36, 36),
            accent=(139, 66, 57),
            accent_dim=(88, 52, 47),
            grid=(66, 68, 66),
        ),
    ),
}

_PROMPT_ALIASES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("warehouse", ("factory", "manufacturing", "logistics center")),
    ("laboratory", ("hospital", "medical center", "clinic")),
    ("research facility", ("data center", "datacenter", "tech campus")),
    ("bunker", ("military base", "fortification", "command shelter")),
    ("office", ("corporate hq", "corporate headquarters", "headquarters")),
    ("training facility", ("obstacle course", "drill course", "training course")),
)


def resolve_environment_style(
    canonical_theme: str,
    seed: int,
    original_prompt: str | None = None,
) -> EnvironmentStyle:
    """Return the stable visual family and handcrafted template for a scene.

    Alias handling is deliberately presentation-only: it never replaces the
    ``SceneConfig`` selected by the compiler and cannot alter map topology.
    """

    family = _family_from_prompt(original_prompt)
    if family is None:
        normalized_theme = _normalize(canonical_theme)
        family = (
            normalized_theme
            if normalized_theme in SUPPORTED_VISUAL_FAMILIES
            else "training facility"
        )

    display_name, variant_names, palette = _FAMILY_METADATA[family]
    variant_index = seed % len(variant_names)
    return EnvironmentStyle(
        family=family,
        display_name=display_name,
        variant_index=variant_index,
        variant_code=chr(ord("A") + variant_index),
        variant_name=variant_names[variant_index],
        palette=palette,
    )


def _family_from_prompt(prompt: str | None) -> str | None:
    if not prompt:
        return None
    normalized = _normalize(prompt)

    # Explicit supported family names always take precedence over aliases.
    for family in sorted(SUPPORTED_VISUAL_FAMILIES, key=len, reverse=True):
        if _contains_phrase(normalized, family):
            return family
    for family, aliases in _PROMPT_ALIASES:
        if any(_contains_phrase(normalized, alias) for alias in aliases):
            return family
    return None


def _normalize(value: str) -> str:
    return " ".join(value.casefold().replace("-", " ").split())


def _contains_phrase(text: str, phrase: str) -> bool:
    return re.search(rf"\b{re.escape(phrase)}\b", text) is not None
