"""Inspectable tactical route metrics and the resulting route decision."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from src.models.tiles import Point


@dataclass(frozen=True, slots=True)
class RouteAssessment:
    """Measured and scored properties for one complete objective route."""

    route_name: str
    path: tuple[Point, ...]
    path_length: int
    exposed_tile_count: int
    exposure_ratio: float
    cumulative_risk: float
    configured_route_risk: float
    minimum_guard_distance: int
    requires_keycard: bool
    keycard_on_route: bool
    expected_penalty: float
    estimated_success_likelihood: float
    tactical_score: float
    strengths: tuple[str, ...]
    weaknesses: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["path"] = [list(point) for point in self.path]
        return data


@dataclass(frozen=True, slots=True)
class TacticalDecision:
    """Selected route plus both alternatives and a fact-based explanation."""

    selected_route: str
    selected_path: tuple[Point, ...]
    short_route_assessment: RouteAssessment
    long_route_assessment: RouteAssessment
    explanation: str
    confidence_margin: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "selected_route": self.selected_route,
            "selected_path": [list(point) for point in self.selected_path],
            "short_route_assessment": self.short_route_assessment.to_dict(),
            "long_route_assessment": self.long_route_assessment.to_dict(),
            "explanation": self.explanation,
            "confidence_margin": self.confidence_margin,
        }

