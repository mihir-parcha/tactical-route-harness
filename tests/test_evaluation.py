"""Focused Checkpoint 3 tests for deterministic batch evaluation."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from src.cli import main
from src.evaluation import (
    CSV_COLUMNS,
    STANDARD_PROMPT_SET,
    evaluate_batch,
    evaluate_single_run,
    export_batch,
    prompt_set,
)


def test_identical_batch_requests_are_deterministic() -> None:
    first = evaluate_batch((0, 1), ("shortest", "risk", "tactical"))
    second = evaluate_batch((0, 1), ("shortest", "risk", "tactical"))
    assert first == second
    assert first.to_dict() == second.to_dict()


def test_total_count_and_agent_aggregation_are_correct() -> None:
    result = evaluate_batch((0, 1, 2), ("shortest", "risk", "tactical"))
    assert result.seed_count == 3
    assert result.prompt_count == 1
    assert result.agent_count == 3
    assert result.total_run_count == 9
    assert result.successful_execution_count == 9
    assert result.failed_execution_count == 0
    assert all(aggregate.total_runs == 3 for aggregate in result.agent_aggregates)
    assert all(aggregate.success_rate == 1.0 for aggregate in result.agent_aggregates)


def test_detection_and_route_rate_denominators_use_applicable_runs() -> None:
    def fail_one(seed: int, agent: str, prompt: str | None):
        if seed == 0 and agent == "risk":
            raise RuntimeError("injected evaluation failure")
        return evaluate_single_run(seed, agent, prompt)

    result = evaluate_batch(
        (0, 1),
        ("shortest", "risk"),
        single_run_evaluator=fail_one,
    )
    shortest, risk = result.agent_aggregates
    assert shortest.success_rate == 1.0
    assert shortest.detection_rate == 1.0
    assert shortest.short_route_selection_rate == 1.0
    assert shortest.long_route_selection_rate == 0.0
    assert risk.total_runs == 2
    assert risk.successful_runs == 1
    assert risk.failed_runs == 1
    assert risk.execution_failure_count == 1
    assert risk.success_rate == 0.5  # all scheduled runs
    assert risk.detection_rate == 0.0  # one completed run
    assert risk.long_route_selection_rate == 1.0  # one classified run


def test_non_tactical_fields_are_null_and_tactical_fields_are_populated() -> None:
    result = evaluate_batch((42,), ("shortest", "risk", "tactical"))
    shortest, risk, tactical = result.runs
    for run in (shortest, risk):
        assert run.tactical_short_score is None
        assert run.tactical_long_score is None
        assert run.tactical_confidence_margin is None
    assert tactical.tactical_short_score is not None
    assert tactical.tactical_long_score is not None
    assert tactical.tactical_confidence_margin is not None
    assert tactical.selected_route in {"short", "long"}


def test_failed_run_is_recorded_and_does_not_stop_batch() -> None:
    def fail_one(seed: int, agent: str, prompt: str | None):
        if seed == 1 and agent == "tactical":
            raise LookupError("deliberate test failure")
        return evaluate_single_run(seed, agent, prompt)

    result = evaluate_batch(
        (0, 1, 2),
        ("tactical",),
        single_run_evaluator=fail_one,
    )
    assert result.total_run_count == 3
    assert result.successful_execution_count == 2
    assert result.failed_execution_count == 1
    failed = result.runs[1]
    assert failed.seed == 1
    assert failed.agent_name == "tactical"
    assert failed.terminal_reason == "execution_error"
    assert failed.error_type == "LookupError"
    assert failed.error == "deliberate test failure"
    assert result.runs[2].error is None


def test_csv_and_json_exports_include_raw_failures_and_expected_structure(
    tmp_path: Path,
) -> None:
    def fail_one(seed: int, agent: str, prompt: str | None):
        if agent == "risk":
            raise ValueError("exported failure")
        return evaluate_single_run(seed, agent, prompt)

    result = evaluate_batch(
        (0,),
        ("shortest", "risk", "tactical"),
        single_run_evaluator=fail_one,
    )
    csv_path, json_path = export_batch(result, tmp_path / "nested" / "experiment")

    with csv_path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert tuple(rows[0]) == CSV_COLUMNS
    assert len(rows) == result.total_run_count
    assert rows[1]["error_type"] == "ValueError"
    assert rows[1]["error"] == "exported failure"

    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert tuple(payload) == (
        "configuration_summary",
        "totals",
        "runs",
        "agent_aggregates",
        "prompt_aggregates",
    )
    assert payload["totals"]["total_run_count"] == 3
    assert payload["totals"]["failed_execution_count"] == 1
    assert payload["runs"][1]["error_type"] == "ValueError"


def test_exports_are_byte_deterministic(tmp_path: Path) -> None:
    result = evaluate_batch((0, 1), ("shortest", "tactical"))
    first_csv, first_json = export_batch(result, tmp_path / "first")
    second_csv, second_json = export_batch(result, tmp_path / "second")
    assert first_csv.read_bytes() == second_csv.read_bytes()
    assert first_json.read_bytes() == second_json.read_bytes()


def test_standard_prompt_set_expands_in_stable_order() -> None:
    assert prompt_set("standard") == STANDARD_PROMPT_SET
    assert len(STANDARD_PROMPT_SET) == 5
    result = evaluate_batch((0,), ("shortest",), STANDARD_PROMPT_SET)
    assert result.prompt_count == 5
    assert result.total_run_count == 5
    assert [aggregate.prompt for aggregate in result.prompt_aggregates] == list(
        STANDARD_PROMPT_SET
    )
    assert [aggregate.theme for aggregate in result.prompt_aggregates] == [
        "warehouse",
        "bunker",
        "office",
        "research facility",
        "laboratory",
    ]


def test_cli_batch_mode_prints_summary_without_starting_graphics(
    capsys: pytest.CaptureFixture[str],
) -> None:
    exit_code = main(["--batch", "--seeds", "2", "--agents", "shortest", "tactical"])
    output = capsys.readouterr().out
    assert exit_code == 0
    assert "Batch Evaluation" in output
    assert "shortest" in output
    assert "tactical" in output
    assert "Total runs: 4" in output
    assert "Failed executions: 0" in output


def test_cli_batch_prompt_set_exports_both_files(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    prefix = tmp_path / "checkpoint3"
    exit_code = main(
        [
            "--batch",
            "--seeds",
            "1",
            "--agents",
            "risk",
            "--prompt-set",
            "standard",
            "--output",
            str(prefix),
        ]
    )
    output = capsys.readouterr().out
    assert exit_code == 0
    assert "Prompts: 5" in output
    assert "Total runs: 5" in output
    assert prefix.with_suffix(".csv").is_file()
    assert prefix.with_suffix(".json").is_file()


def test_prompt_and_prompt_set_are_mutually_exclusive() -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(
            [
                "--batch",
                "--prompt",
                "Create a medium laboratory",
                "--prompt-set",
                "standard",
            ]
        )
    assert exc_info.value.code == 2


@pytest.mark.parametrize(
    "arguments",
    (
        ["--batch", "--seed", "4"],
        ["--batch", "--agent", "risk"],
        ["--headless", "--seeds", "4"],
    ),
)
def test_batch_specific_and_single_run_options_fail_when_mixed(
    arguments: list[str],
) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(arguments)
    assert exc_info.value.code == 2
