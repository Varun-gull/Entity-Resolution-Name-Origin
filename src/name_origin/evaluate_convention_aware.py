"""Compare origin-blind baseline vs convention-aware matching."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import sys

from src.name_origin.baseline_matcher import score_pair as baseline_score_pair
from src.name_origin.convention_aware_matcher import score_pair_convention_aware
from src.name_origin.evaluate_baseline import compute_metrics, read_name_pairs, _parse_bool


DEFAULT_DATA_PATH = Path("data/week2_name_pairs.csv")


def evaluate_rows(rows: list[dict[str, str]]) -> list[dict[str, object]]:
    evaluated = []
    for row in rows:
        baseline = baseline_score_pair(row["primary_name"], row["variant_name"])
        smart = score_pair_convention_aware(row["primary_name"], row["variant_name"])
        evaluated.append(
            {
                "convention_family": row["convention_family"],
                "primary_name": row["primary_name"],
                "variant_name": row["variant_name"],
                "expected": _parse_bool(row["match_expected"]),
                "baseline_predicted": baseline.decision,
                "baseline_score": baseline.score,
                "predicted": smart.decision,
                "score": smart.score,
                "rule": smart.rule,
                "explanation": smart.explanation,
            }
        )
    return evaluated


def _baseline_view(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    return [
        {
            **row,
            "predicted": row["baseline_predicted"],
            "score": row["baseline_score"],
        }
        for row in rows
    ]


def print_comparison(evaluated: list[dict[str, object]]) -> None:
    baseline_metrics = compute_metrics(_baseline_view(evaluated))
    smart_metrics = compute_metrics(evaluated)
    print("Convention-aware comparison report")
    print(
        f"baseline: precision={baseline_metrics.precision:.2f} "
        f"recall={baseline_metrics.recall:.2f} f1={baseline_metrics.f1:.2f} "
        f"accuracy={baseline_metrics.accuracy:.2f}"
    )
    print(
        f"smart:    precision={smart_metrics.precision:.2f} "
        f"recall={smart_metrics.recall:.2f} f1={smart_metrics.f1:.2f} "
        f"accuracy={smart_metrics.accuracy:.2f}"
    )
    print(f"f1 lift:  {smart_metrics.f1 - baseline_metrics.f1:+.2f}")
    print()

    grouped: dict[str, list[dict[str, object]]] = defaultdict(list)
    for row in evaluated:
        grouped[str(row["convention_family"])].append(row)

    print("by convention family:")
    for family in sorted(grouped):
        baseline_family = compute_metrics(_baseline_view(grouped[family]))
        smart_family = compute_metrics(grouped[family])
        print(
            f"- {family}: baseline_f1={baseline_family.f1:.2f} "
            f"smart_f1={smart_family.f1:.2f} lift={smart_family.f1 - baseline_family.f1:+.2f}"
        )

    improved = [
        row
        for row in evaluated
        if row["baseline_predicted"] != row["expected"] and row["predicted"] == row["expected"]
    ]
    if improved:
        print()
        print("fixed baseline misses:")
        for row in improved[:20]:
            print(
                f"- {row['convention_family']}: {row['primary_name']} vs {row['variant_name']} "
                f"rule={row['rule']} baseline={row['baseline_score']:.2f} smart={row['score']:.2f}"
            )


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    data_path = Path(args[0]) if args else DEFAULT_DATA_PATH
    rows = read_name_pairs(data_path)
    evaluated = evaluate_rows(rows)
    print_comparison(evaluated)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
