"""Checkpoint 1 command-line entry point for headless and graphical modes."""

from __future__ import annotations

import argparse
import logging
from collections.abc import Sequence

from src.agents import RiskAwareAgent, ShortestPathAgent
from src.config import SceneConfig
from src.errors import TacticalRouteError
from src.generation import generate_scene, validate_scene
from src.models.results import RunResult
from src.simulation import SimulationEngine


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="Tactical Route Harness",
        description=(
            "Generate a deterministic two-route tactical scene and replay an "
            "agent that must collect a keycard before extraction."
        ),
    )
    parser.add_argument("--seed", type=int, default=42, help="deterministic scene seed")
    parser.add_argument(
        "--agent",
        choices=("shortest", "risk"),
        default="risk",
        help="route planner to execute (default: risk)",
    )
    parser.add_argument(
        "--headless", action="store_true", help="run once without opening Pygame"
    )
    parser.add_argument(
        "--playback-speed",
        type=_positive_float,
        default=6.0,
        metavar="STEPS_PER_SECOND",
        help="graphical replay speed (default: 6)",
    )
    parser.add_argument("--debug", action="store_true", help="show debug diagnostics")
    parser.add_argument("--smoke-frames", type=int, help=argparse.SUPPRESS)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.debug else logging.WARNING,
        format="%(levelname)s: %(message)s",
    )
    try:
        config = SceneConfig(seed=args.seed)
        if args.headless:
            scene = generate_scene(config)
            planner = _planner(args.agent)
            result = SimulationEngine(scene).run(planner)
            _print_summary(result)
            if args.debug:
                report = validate_scene(scene)
                logging.debug("validation=%s", report.summary())
                logging.debug("metrics=%s", report.metrics)
            return 0 if result.success else 1

        from src.rendering.pygame_app import PygameReplayApp

        app = PygameReplayApp(
            config,
            args.agent,
            playback_speed=args.playback_speed,
            max_frames=args.smoke_frames,
        )
        app.run()
        return 0
    except TacticalRouteError as exc:
        if args.debug:
            logging.exception("Tactical Route Harness failed")
        else:
            print(f"Error: {exc}")
        return 2


def _planner(agent_type: str):
    if agent_type == "shortest":
        return ShortestPathAgent()
    if agent_type == "risk":
        return RiskAwareAgent()
    raise ValueError(f"unsupported agent selection: {agent_type}")


def _print_summary(result: RunResult) -> None:
    print("Tactical Route Harness - Headless Result")
    print(f"  Scene: {result.scene_id}")
    print(f"  Seed: {result.seed}")
    print(f"  Agent: {result.agent_type}")
    print(f"  Success: {result.success}")
    print(f"  Steps: {result.steps}")
    print(f"  Keycard collected: {result.keycard_collected}")
    print(f"  Detected: {result.detected}")
    print(f"  Locked-door attempts: {result.locked_door_attempts}")
    print(f"  Reward: {result.total_reward}")
    if result.failure_reason:
        print(f"  Failure: {result.failure_reason}")


def _positive_float(value: str) -> float:
    parsed = float(value)
    if parsed <= 0:
        raise argparse.ArgumentTypeError("must be positive")
    return parsed

