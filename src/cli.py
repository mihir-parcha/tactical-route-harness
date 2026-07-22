"""Command-line entry point for single-scene and batch evaluation modes."""

from __future__ import annotations

import argparse
import logging
from collections.abc import Sequence

from src.agents import RiskAwareAgent, ShortestPathAgent, TacticalAgent
from src.config import SceneConfig
from src.errors import TacticalRouteError
from src.generation import generate_scene, validate_scene
from src.models.results import RunResult
from src.models.tactical import TacticalDecision
from src.prompting import PromptCompilationResult, compile_scene_prompt
from src.simulation import SimulationEngine


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="Tactical Route Harness",
        description=(
            "Generate a deterministic two-route tactical scene and replay an "
            "agent that must collect a keycard before extraction."
        ),
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help=(
            "deterministic scene seed; overrides a seed in --prompt "
            "(default without either: 42)"
        ),
    )
    parser.add_argument(
        "--prompt",
        type=str,
        help=(
            "offline scene description, e.g. 'compact warehouse with a "
            "dangerous shortcut'; unknown wording uses safe defaults"
        ),
    )
    parser.add_argument(
        "--agent",
        choices=("shortest", "risk", "tactical"),
        default=None,
        help=(
            "route planner: raw distance, risk-weighted A*, or explicit "
            "two-route tactical scoring (default: risk)"
        ),
    )
    parser.add_argument(
        "--headless", action="store_true", help="run once without opening Pygame"
    )
    parser.add_argument(
        "--batch",
        action="store_true",
        help="evaluate multiple seeds and agents headlessly",
    )
    parser.add_argument(
        "--seeds",
        type=_positive_int,
        default=None,
        metavar="N",
        help="batch seeds 0 through N-1 (default: 25)",
    )
    parser.add_argument(
        "--agents",
        nargs="+",
        choices=("shortest", "risk", "tactical"),
        help="agents included in batch mode (default: all three)",
    )
    parser.add_argument(
        "--prompt-set",
        choices=("standard",),
        help="named prompt suite for batch mode; cannot be combined with --prompt",
    )
    parser.add_argument(
        "--output",
        metavar="PATH",
        help="batch output prefix; writes PATH.csv and PATH.json",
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
    if args.prompt is not None and args.prompt_set is not None:
        parser.error("--prompt and --prompt-set cannot be used together")
    if args.batch and args.seed is not None:
        parser.error("--seed cannot be used with --batch; use --seeds")
    if args.batch and args.agent is not None:
        parser.error("--agent cannot be used with --batch; use --agents")
    if not args.batch and (
        args.seeds is not None
        or args.agents is not None
        or args.prompt_set is not None
        or args.output is not None
    ):
        parser.error("--seeds, --agents, --prompt-set, and --output require --batch")
    try:
        if args.batch:
            return _run_batch(args)
        agent_name = args.agent or "risk"
        prompt_result = (
            compile_scene_prompt(args.prompt, seed_override=args.seed)
            if args.prompt is not None
            else None
        )
        config = (
            prompt_result.selected_config
            if prompt_result is not None
            else SceneConfig(seed=args.seed if args.seed is not None else 42)
        )
        if args.headless:
            scene = generate_scene(config)
            planner = _planner(agent_name)
            result = SimulationEngine(scene).run(planner)
            tactical_decision = (
                planner.last_decision if isinstance(planner, TacticalAgent) else None
            )
            _print_summary(result, prompt_result, tactical_decision)
            if args.debug:
                report = validate_scene(scene)
                logging.debug("validation=%s", report.summary())
                logging.debug("metrics=%s", report.metrics)
            return 0 if result.success else 1

        from src.rendering.pygame_app import PygameReplayApp

        app = PygameReplayApp(
            config,
            agent_name,
            playback_speed=args.playback_speed,
            max_frames=args.smoke_frames,
            prompt_result=prompt_result,
        )
        app.run()
        return 0
    except (TacticalRouteError, OSError) as exc:
        if args.debug:
            logging.exception("Tactical Route Harness failed")
        else:
            print(f"Error: {exc}")
        return 2


def _run_batch(args: argparse.Namespace) -> int:
    """Run the deterministic batch harness without importing Pygame."""

    from src.evaluation import (
        SUPPORTED_EVALUATION_AGENTS,
        evaluate_batch,
        export_batch,
        format_batch_summary,
        prompt_set,
    )

    prompts: tuple[str | None, ...]
    if args.prompt_set is not None:
        prompts = prompt_set(args.prompt_set)
    elif args.prompt is not None:
        prompts = (args.prompt,)
    else:
        prompts = (None,)
    result = evaluate_batch(
        tuple(range(args.seeds if args.seeds is not None else 25)),
        tuple(args.agents or SUPPORTED_EVALUATION_AGENTS),
        prompts,
    )
    print(format_batch_summary(result))
    for run in result.runs:
        if run.error is not None:
            prompt_label = run.prompt if run.prompt is not None else "<default>"
            print(
                "Failure: "
                f"seed={run.seed} agent={run.agent_name} prompt={prompt_label!r} "
                f"{run.error_type}: {run.error}"
            )
    if args.output is not None:
        csv_path, json_path = export_batch(result, args.output)
        print(f"CSV: {csv_path}")
        print(f"JSON: {json_path}")
    return 0 if result.failed_execution_count == 0 else 1


def _planner(agent_type: str):
    if agent_type == "shortest":
        return ShortestPathAgent()
    if agent_type == "risk":
        return RiskAwareAgent()
    if agent_type == "tactical":
        return TacticalAgent()
    raise ValueError(f"unsupported agent selection: {agent_type}")


def _print_summary(
    result: RunResult,
    prompt_result: PromptCompilationResult | None = None,
    tactical_decision: TacticalDecision | None = None,
) -> None:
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
    if tactical_decision is not None:
        short = tactical_decision.short_route_assessment
        long = tactical_decision.long_route_assessment
        selected = (
            short if tactical_decision.selected_route == "short" else long
        )
        print("  Tactical analysis:")
        print(f"    Selected route: {tactical_decision.selected_route}")
        print(f"    Selected path length: {selected.path_length}")
        print(
            f"    Scores: short={short.tactical_score:.3f}, "
            f"long={long.tactical_score:.3f}"
        )
        print(
            f"    Exposed tiles: short={short.exposed_tile_count}, "
            f"long={long.exposed_tile_count}"
        )
        print(
            f"    Cumulative risk: short={short.cumulative_risk:.2f}, "
            f"long={long.cumulative_risk:.2f}"
        )
        print(f"    Confidence margin: {tactical_decision.confidence_margin:.3f}")
        print(f"    Explanation: {tactical_decision.explanation}")
    if prompt_result is not None:
        config = prompt_result.selected_config
        print("  Prompt configuration:")
        print(f"    Theme: {prompt_result.theme}")
        print(f"    Difficulty: {prompt_result.difficulty}")
        print(f"    Map size: {config.map_size} ({config.map_width}x{config.map_height})")
        print(
            "    Route risk: "
            f"short={config.short_route_risk:.2f}, long={config.long_route_risk:.2f}"
        )
        print(f"    Defaults used: {prompt_result.used_defaults}")
        for warning in prompt_result.warnings:
            print(f"    Warning: {warning}")
    if result.failure_reason:
        print(f"  Failure: {result.failure_reason}")


def _positive_float(value: str) -> float:
    parsed = float(value)
    if parsed <= 0:
        raise argparse.ArgumentTypeError("must be positive")
    return parsed


def _positive_int(value: str) -> int:
    parsed = int(value)
    if parsed <= 0:
        raise argparse.ArgumentTypeError("must be positive")
    return parsed
