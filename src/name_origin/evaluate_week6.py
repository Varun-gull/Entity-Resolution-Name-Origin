"""Week 6 evaluation report for baseline vs convention-aware matching."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
import statistics
import sys

from src.name_origin.evaluate_baseline import Metrics, compute_metrics, read_name_pairs
from src.name_origin.evaluate_convention_aware import _baseline_view, evaluate_rows


DEFAULT_SYNTHETIC_PATH = Path("data/week6_name_pairs.csv")
REAL_SLICE_PATHS = [
    Path("data/wikidata_name_pairs.csv"),
    Path("data/cross_script_name_pairs.csv"),
]
DEFAULT_REPORT_PATH = Path("docs/week6_evaluation_report.md")


@dataclass(frozen=True)
class FamilyResult:
    family: str
    count: int
    baseline: Metrics
    smart: Metrics

    @property
    def baseline_error_rate(self) -> float:
        return 1.0 - self.baseline.accuracy

    @property
    def smart_error_rate(self) -> float:
        return 1.0 - self.smart.accuracy

    @property
    def f1_lift(self) -> float:
        return self.smart.f1 - self.baseline.f1


def family_results(evaluated: list[dict[str, object]]) -> list[FamilyResult]:
    grouped: dict[str, list[dict[str, object]]] = defaultdict(list)
    for row in evaluated:
        grouped[str(row["convention_family"])].append(row)

    results = []
    for family in sorted(grouped):
        rows = grouped[family]
        results.append(
            FamilyResult(
                family=family,
                count=len(rows),
                baseline=compute_metrics(_baseline_view(rows)),
                smart=compute_metrics(rows),
            )
        )
    return results


def error_uniformity(results: list[FamilyResult]) -> dict[str, float]:
    baseline_errors = [result.baseline_error_rate for result in results]
    smart_errors = [result.smart_error_rate for result in results]
    return {
        "baseline_error_range": max(baseline_errors) - min(baseline_errors),
        "smart_error_range": max(smart_errors) - min(smart_errors),
        "baseline_error_stdev": statistics.pstdev(baseline_errors),
        "smart_error_stdev": statistics.pstdev(smart_errors),
    }


def metric_line(metrics: Metrics) -> str:
    return (
        f"precision={metrics.precision:.2f}, recall={metrics.recall:.2f}, "
        f"F1={metrics.f1:.2f}, accuracy={metrics.accuracy:.2f}"
    )


def report_for_rows(title: str, evaluated: list[dict[str, object]]) -> str:
    baseline = compute_metrics(_baseline_view(evaluated))
    smart = compute_metrics(evaluated)
    results = family_results(evaluated)
    uniformity = error_uniformity(results)

    lines = [
        f"## {title}",
        "",
        f"Rows: {len(evaluated)}",
        "",
        f"- Baseline: {metric_line(baseline)}",
        f"- Convention-aware: {metric_line(smart)}",
        f"- F1 lift: {smart.f1 - baseline.f1:+.2f}",
        "",
        "### Error Uniformity",
        "",
        "| Measure | Baseline | Convention-aware |",
        "| --- | ---: | ---: |",
        (
            f"| Error-rate range across families | {uniformity['baseline_error_range']:.2f} | "
            f"{uniformity['smart_error_range']:.2f} |"
        ),
        (
            f"| Error-rate stdev across families | {uniformity['baseline_error_stdev']:.2f} | "
            f"{uniformity['smart_error_stdev']:.2f} |"
        ),
        "",
        "### Per-Family Lift",
        "",
        "| Family | Rows | Baseline F1 | Smart F1 | Lift | Baseline error | Smart error |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for result in results:
        lines.append(
            f"| {result.family} | {result.count} | {result.baseline.f1:.2f} | "
            f"{result.smart.f1:.2f} | {result.f1_lift:+.2f} | "
            f"{result.baseline_error_rate:.2f} | {result.smart_error_rate:.2f} |"
        )
    lines.append("")
    return "\n".join(lines)


def build_report() -> str:
    synthetic = evaluate_rows(read_name_pairs(DEFAULT_SYNTHETIC_PATH))
    real_rows = []
    for path in REAL_SLICE_PATHS:
        real_rows.extend(evaluate_rows(read_name_pairs(path)))

    return "\n".join(
        [
            "# Week 6 Evaluation Report",
            "",
            "This report compares the origin-blind baseline with the convention-aware matcher.",
            "The synthetic section is the scaled Week 6 benchmark. The real slice is reported separately from Wikidata and cross-script labels.",
            "",
            report_for_rows("Scaled Synthetic Benchmark", synthetic),
            report_for_rows("Human-Checkable Real/Wikidata Slice", real_rows),
        ]
    )


def write_report(path: Path = DEFAULT_REPORT_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(build_report(), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    output_path = Path(args[0]) if args else DEFAULT_REPORT_PATH
    write_report(output_path)
    print(f"Wrote Week 6 report to {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
