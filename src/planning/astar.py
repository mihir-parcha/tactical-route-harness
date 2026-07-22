"""Deterministic four-neighbor A* with injected passability and costs."""

from __future__ import annotations

import heapq
import itertools
from collections.abc import Callable

from src.models.tiles import Point

Passability = Callable[[Point], bool]
MovementCost = Callable[[Point, Point], float]
Heuristic = Callable[[Point, Point], float]

_MOVES: tuple[Point, ...] = ((0, -1), (-1, 0), (1, 0), (0, 1))


def manhattan_distance(a: Point, b: Point) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def astar_path(
    start: Point,
    goal: Point,
    *,
    passable: Passability,
    movement_cost: MovementCost | None = None,
    heuristic: Heuristic = manhattan_distance,
) -> tuple[Point, ...] | None:
    """Return an inclusive least-cost path, or ``None`` when unreachable."""

    if not passable(start) or not passable(goal):
        return None
    if start == goal:
        return (start,)
    movement_cost = movement_cost or (lambda _current, _neighbor: 1.0)
    frontier: list[tuple[float, float, int, Point]] = []
    order = itertools.count()
    heapq.heappush(frontier, (heuristic(start, goal), 0.0, next(order), start))
    came_from: dict[Point, Point] = {}
    best_cost: dict[Point, float] = {start: 0.0}

    while frontier:
        _priority, current_cost, _order, current = heapq.heappop(frontier)
        if current_cost != best_cost.get(current):
            continue
        if current == goal:
            return _reconstruct(came_from, start, goal)
        for dx, dy in _MOVES:
            neighbor = (current[0] + dx, current[1] + dy)
            if not passable(neighbor):
                continue
            step_cost = movement_cost(current, neighbor)
            if step_cost <= 0:
                raise ValueError("A* movement costs must be positive")
            candidate_cost = current_cost + step_cost
            if candidate_cost >= best_cost.get(neighbor, float("inf")):
                continue
            best_cost[neighbor] = candidate_cost
            came_from[neighbor] = current
            priority = candidate_cost + heuristic(neighbor, goal)
            heapq.heappush(
                frontier, (priority, candidate_cost, next(order), neighbor)
            )
    return None


def _reconstruct(
    came_from: dict[Point, Point], start: Point, goal: Point
) -> tuple[Point, ...]:
    current = goal
    path = [current]
    while current != start:
        current = came_from[current]
        path.append(current)
    path.reverse()
    return tuple(path)

