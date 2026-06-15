"""Evaluate rules-first convention detector on a labeled validation set."""

from __future__ import annotations

from collections import defaultdict
import csv
from dataclasses import dataclass
from pathlib import Path
import sys

from src.name_origin.convention_detector import detect_convention


DEFAULT_DATA_PATH = Path("data/convention_detector_validation.csv")


@dataclass(frozen=True)
class DetectorFamilyMetrics:
    expected: int
    correct: int
    accuracy: float


def _parse_expected(value: str) -> set[str]:
    return {item.strip() for item in value.split("|") if item.strip()}


def read_validation_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as csv_file:
        return list(csv.DictReader(csv_file))


def evaluate_rows(rows: list[dict[str, str]]) -> list[dict[str, object]]:
    evaluated = []
    for row in rows:
        expected = _parse_expected(row["expected_families"])
        detected = set(detect_convention(row["name"]).detected_families)
        evaluated.append(
            {
                "name": row["name"],
                "expected": expected,
                "detected": detected,
                "correct": expected.issubset(detected),
                "note": row.get("note", ""),
            }
        )
    return evaluated


def overall_accuracy(evaluated: list[dict[str, object]]) -> float:
    if not evaluated:
        return 0.0
    correct = sum(bool(row["correct"]) for row in evaluated)
    return correct / len(evaluated)


def family_metrics(evaluated: list[dict[str, object]]) -> dict[str, DetectorFamilyMetrics]:
    counts: dict[str, dict[str, int]] = defaultdict(lambda: {"expected": 0, "correct": 0})
    for row in evaluated:
        expected = row["expected"]
        detected = row["detected"]
        if not isinstance(expected, set) or not isinstance(detected, set):
            continue
        for family in expected:
            counts[family]["expected"] += 1
            if family in detected:
                counts[family]["correct"] += 1

    return {
        family: DetectorFamilyMetrics(
            expected=count["expected"],
            correct=count["correct"],
            accuracy=(count["correct"] / count["expected"]) if count["expected"] else 0.0,
        )
        for family, count in counts.items()
    }


def print_report(evaluated: list[dict[str, object]]) -> None:
    print("Convention detector validation report")
    print(f"overall accuracy: {overall_accuracy(evaluated):.2f}")
    print()
    print("by expected family:")
    for family, metrics in sorted(family_metrics(evaluated).items()):
        print(
            f"- {family}: accuracy={metrics.accuracy:.2f} "
            f"({metrics.correct}/{metrics.expected})"
        )

    misses = [row for row in evaluated if not row["correct"]]
    if misses:
        print()
        print("misses:")
        for row in misses:
            expected = ", ".join(sorted(row["expected"]))
            detected = ", ".join(sorted(row["detected"]))
            print(f"- {row['name']}: expected={expected} detected={detected}")


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    data_path = Path(args[0]) if args else DEFAULT_DATA_PATH
    rows = read_validation_rows(data_path)
    evaluated = evaluate_rows(rows)
    print_report(evaluated)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
