"""Central prompt suites for repeatable comparative experiments."""

STANDARD_PROMPT_SET: tuple[str, ...] = (
    "Generate a compact warehouse with a dangerous shortcut and a safer keycard route",
    "Create a difficult bunker with a heavily guarded shortcut",
    "Create an easy office with a risky short route",
    "Generate a large research facility with a protected route",
    "Create a medium laboratory",
)


def prompt_set(name: str) -> tuple[str, ...]:
    """Return a named prompt suite, rejecting unsupported names clearly."""

    if name == "standard":
        return STANDARD_PROMPT_SET
    raise ValueError(f"unsupported prompt set: {name}")
