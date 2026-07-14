"""Evaluate the current matcher on the independent holdout dataset."""

from __future__ import annotations

from pathlib import Path
import sys

from src.name_origin.evaluate_baseline import compute_metrics, read_name_pairs
from src.name_origin.evaluate_convention_aware import _baseline_view, evaluate_rows
from src.name_origin.evaluate_week6 import report_for_rows


DEFAULT_DATA_PATH = Path("data/holdout_name_pairs.csv")
DEFAULT_REPORT_PATH = Path("docs/holdout_evaluation_report.md")


def _decision_label(value: bool) -> str:
    return "match" if value else "no match"


def missed_rows(evaluated: list[dict[str, object]]) -> list[dict[str, object]]:
    """Rows where the current convention-aware matcher disagrees with the label."""
    return [row for row in evaluated if bool(row["predicted"]) != bool(row["expected"])]


def build_report(data_path: Path = DEFAULT_DATA_PATH) -> str:
    evaluated = evaluate_rows(read_name_pairs(data_path))
    baseline = compute_metrics(_baseline_view(evaluated))
    smart = compute_metrics(evaluated)
    misses = missed_rows(evaluated)

    lines = [
        "# Holdout Evaluation Report",
        "",
        f"Dataset: `{data_path}`",
        "",
        "This holdout dataset uses the same CSV schema as the main name-pair evaluation files, but it is separate from the earlier Week 2/Week 6 datasets.",
        "Use it to test the current matcher and identify new rules that would improve accuracy.",
        "",
        report_for_rows("Independent Holdout Dataset", evaluated),
        "## Current Misses To Investigate",
        "",
        f"- Baseline accuracy: `{baseline.accuracy:.2f}`",
        f"- Convention-aware accuracy: `{smart.accuracy:.2f}`",
        f"- Missed rows: `{len(misses)}`",
        "",
        "| Family | Pair | Expected | Predicted | Baseline score | Smart score | Rule |",
        "| --- | --- | --- | --- | ---: | ---: | --- |",
    ]
    for row in misses:
        pair = f"{row['primary_name']} vs {row['variant_name']}"
        lines.append(
            f"| {row['convention_family']} | {pair} | {_decision_label(bool(row['expected']))} | "
            f"{_decision_label(bool(row['predicted']))} | {float(row['baseline_score']):.2f} | "
            f"{float(row['score']):.2f} | {row['rule']} |"
        )
    lines.append("")
    return "\n".join(lines)


def write_report(output_path: Path = DEFAULT_REPORT_PATH, data_path: Path = DEFAULT_DATA_PATH) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(build_report(data_path), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    data_path = Path(args[0]) if args else DEFAULT_DATA_PATH
    output_path = Path(args[1]) if len(args) > 1 else DEFAULT_REPORT_PATH
    write_report(output_path, data_path)
    print(f"Wrote holdout report to {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
