"""Shared visual language for the autonomous-planning interface."""

from __future__ import annotations

import pygame

BACKGROUND = (20, 24, 29)  # #14181d
PANEL = (16, 20, 25)
SURFACE = (25, 31, 37)
SURFACE_RAISED = (30, 37, 44)
BORDER = (55, 66, 77)
BORDER_SOFT = (39, 48, 57)

TEXT = (225, 231, 236)
TEXT_MUTED = (145, 157, 168)
TEXT_DIM = (91, 103, 114)

WALL = (37, 46, 55)
WALL_EDGE = (54, 66, 77)
TRAVERSABLE = (112, 120, 128)
GRID = (76, 84, 92)

ELECTRIC_BLUE = (31, 174, 255)
ELECTRIC_BLUE_DIM = (18, 91, 137)
CYAN = (56, 211, 224)
ORANGE = (222, 139, 48)
ORANGE_DIM = (105, 70, 36)
GUARD_RED = (151, 42, 48)
VISION_RED = (188, 47, 53, 64)
GOLD = (218, 174, 59)

SUCCESS = (73, 184, 130)
FAILURE = (201, 69, 76)
WARNING = (213, 164, 70)


def ui_font(size: int, *, bold: bool = False) -> pygame.font.Font:
    """Return a clean platform sans-serif with a portable fallback."""

    return pygame.font.SysFont(
        "segoeui,arial,dejavusans",
        size,
        bold=bold,
    )
