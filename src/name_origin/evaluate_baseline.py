"""Evaluate the origin-blind baseline matcher by convention family."""

from __future__ import annotations

from collections import defaultdict
import csv
from dataclasses import dataclass
from pathlib import Path
import sys

from src.name_origin.baseline_matcher import score_pair


DEFAULT_DATA_PATH = Path("data/week2_name_pairs.csv")


@dataclass(frozen=True)
class Metrics:
    precision: float
    recall: float
    f1: float
    accuracy: float
    tp: int
    fp: int
    tn: int
    fn: int


def _parse_bool(value: str) -> bool:
    return value.strip().lower() in {"true", "1", "yes", "y"}


def compute_metrics(rows: list[dict[str, object]]) -> Metrics:
    """Compute classification metrics from evaluated rows."""
    tp = sum(row["expected"] and row["predicted"] for row in rows)
    fp = sum(not row["expected"] and row["predicted"] for row in rows)
    tn = sum(not row["expected"] and not row["predicted"] for row in rows)
    fn = sum(row["expected"] and not row["predicted"] for row in rows)

    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    accuracy = (tp + tn) / len(rows) if rows else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if precision + recall else 0.0

    return Metrics(
        precision=precision,
        recall=recall,
        f1=f1,
        accuracy=accuracy,
        tp=tp,
        fp=fp,
        tn=tn,
        fn=fn,
    )


def evaluate_rows(rows: list[dict[str, str]]) -> list[dict[str, object]]:
    """Score CSV rows with the origin-blind baseline matcher."""
    evaluated = []
    for row in rows:
        result = score_pair(row["primary_name"], row["variant_name"])
        evaluated.append(
            {
                "convention_family": row["convention_family"],
                "primary_name": row["primary_name"],
                "variant_name": row["variant_name"],
                "expected": _parse_bool(row["match_expected"]),
                "predicted": result.decision,
                "score": result.score,
                "note": row.get("structural_note", ""),
            }
        )
    return evaluated


def read_name_pairs(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as csv_file:
        return list(csv.DictReader(csv_file))


def print_report(evaluated: list[dict[str, object]]) -> None:
    """Print an overall and per-family baseline report."""
    overall = compute_metrics(evaluated)
    print("Origin-blind baseline report")
    print(
        f"overall: precision={overall.precision:.2f} "
        f"recall={overall.recall:.2f} f1={overall.f1:.2f} "
        f"accuracy={overall.accuracy:.2f} "
        f"(tp={overall.tp}, fp={overall.fp}, tn={overall.tn}, fn={overall.fn})"
    )
    print()

    grouped: dict[str, list[dict[str, object]]] = defaultdict(list)
    for row in evaluated:
        grouped[str(row["convention_family"])].append(row)

    print("by convention family:")
    for family in sorted(grouped):
        metrics = compute_metrics(grouped[family])
        print(
            f"- {family}: precision={metrics.precision:.2f} "
            f"recall={metrics.recall:.2f} f1={metrics.f1:.2f} "
            f"accuracy={metrics.accuracy:.2f} "
            f"(tp={metrics.tp}, fp={metrics.fp}, tn={metrics.tn}, fn={metrics.fn})"
        )

    misses = [
        row
        for row in evaluated
        if bool(row["expected"]) != bool(row["predicted"])
    ]
    if misses:
        print()
        print("missed decisions:")
        for row in misses:
            expected = "match" if row["expected"] else "no match"
            predicted = "match" if row["predicted"] else "no match"
            print(
                f"- {row['convention_family']}: {row['primary_name']} vs "
                f"{row['variant_name']} expected={expected} predicted={predicted} "
                f"score={row['score']:.2f}"
            )


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    data_path = Path(args[0]) if args else DEFAULT_DATA_PATH
    rows = read_name_pairs(data_path)
    evaluated = evaluate_rows(rows)
    print_report(evaluated)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
