"""Domain-specific exceptions shown cleanly by the command-line interface."""


class TacticalRouteError(Exception):
    """Base class for expected application errors."""


class ConfigurationError(TacticalRouteError, ValueError):
    """Raised when a scene configuration violates a supported bound."""


class GenerationError(TacticalRouteError):
    """Raised when no valid scene can be generated within the retry budget."""


class PlanningError(TacticalRouteError):
    """Raised when a requested plan cannot be constructed."""


class RenderingError(TacticalRouteError):
    """Raised when Pygame cannot create or maintain the replay window."""

