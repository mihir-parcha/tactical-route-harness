"""Small route metrics shared by validation, tests, and the HUD."""

from __future__ import annotations

from src.models.tiles import Point


def movement_steps(path: tuple[Point, ...]) -> int:
    return max(0, len(path) - 1)


def visibility_exposure(path: tuple[Point, ...], visible: frozenset[Point]) -> int:
    return sum(point in visible for point in path)


def is_four_connected(path: tuple[Point, ...]) -> bool:
    return all(
        abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1
        for a, b in zip(path[:-1], path[1:], strict=True)
    )

