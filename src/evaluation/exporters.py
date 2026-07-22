"""Stable CSV and JSON exporters for evaluation results."""

from __future__ import annotations

import csv
import json
from dataclasses import fields
from pathlib import Path

from src.evaluation.models import BatchEvaluationResult, EvaluationRun

CSV_COLUMNS = tuple(field.name for field in fields(EvaluationRun))


def export_batch(
    result: BatchEvaluationResult, output_prefix: str | Path
) -> tuple[Path, Path]:
    """Write `<prefix>.csv` and `<prefix>.json`, creating parents as needed."""

    prefix = Path(output_prefix)
    if prefix.suffix.lower() in {".csv", ".json"}:
        prefix = prefix.with_suffix("")
    csv_path = prefix.with_suffix(".csv")
    json_path = prefix.with_suffix(".json")
    csv_path.parent.mkdir(parents=True, exist_ok=True)

    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(run.to_dict() for run in result.runs)

    with json_path.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(result.to_dict(), handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    return csv_path, json_path
