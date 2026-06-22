"""Week 7 gray-zone tiebreaker evaluation."""

from __future__ import annotations

from pathlib import Path
import sys

from src.name_origin.evaluate_baseline import read_name_pairs, _parse_bool
from src.name_origin.llm_tiebreaker import LOWER_GRAY_ZONE, UPPER_GRAY_ZONE, is_gray_zone, review_pair


DEFAULT_DATA_PATH = Path("data/week6_name_pairs.csv")
DEFAULT_REPORT_PATH = Path("docs/week7_llm_tiebreaker_report.md")
SAMPLE_SIZE = 20


def evaluate_rows(rows: list[dict[str, str]]) -> list[dict[str, object]]:
    evaluated = []
    for row in rows:
        decision = review_pair(row["primary_name"], row["variant_name"], log_path=None, use_ollama=False)
        expected = _parse_bool(row["match_expected"])
        evaluated.append(
            {
                "family": row["convention_family"],
                "name_a": row["primary_name"],
                "name_b": row["variant_name"],
                "expected": expected,
                "escalated": decision.escalated,
                "decision": decision.decision,
                "score": decision.score,
                "smart_score": decision.smart_score,
                "rule": decision.rule,
                "correct": decision.decision == expected,
                "explanation": decision.explanation,
            }
        )
    return evaluated


def gray_zone_error_summary(evaluated: list[dict[str, object]]) -> dict[str, int]:
    gray_rows = [row for row in evaluated if bool(row["escalated"])]
    errors = [row for row in gray_rows if not bool(row["correct"])]
    return {
        "total_rows": len(evaluated),
        "gray_zone_rows": len(gray_rows),
        "gray_zone_errors": len(errors),
        "gray_zone_correct": len(gray_rows) - len(errors),
    }


def sample_explanations(evaluated: list[dict[str, object]], sample_size: int = SAMPLE_SIZE) -> list[dict[str, object]]:
    gray_rows = [row for row in evaluated if bool(row["escalated"])]
    diverse = []
    seen_families = set()
    for row in gray_rows:
        family = str(row["family"])
        if family not in seen_families:
            diverse.append(row)
            seen_families.add(family)
        if len(diverse) >= sample_size:
            return diverse

    for row in gray_rows:
        if row not in diverse:
            diverse.append(row)
        if len(diverse) >= sample_size:
            break
    return diverse


def build_report() -> str:
    rows = read_name_pairs(DEFAULT_DATA_PATH)
    evaluated = evaluate_rows(rows)
    summary = gray_zone_error_summary(evaluated)
    samples = sample_explanations(evaluated)
    gray_rate = summary["gray_zone_rows"] / summary["total_rows"] if summary["total_rows"] else 0.0
    error_rate = summary["gray_zone_errors"] / summary["gray_zone_rows"] if summary["gray_zone_rows"] else 0.0

    lines = [
        "# Week 7 LLM Tiebreaker Report",
        "",
        "This report defines the gray-zone escalation band and shows sample tiebreaker explanations.",
        "The live app can use a local Ollama model for gray-zone cases, with a deterministic fallback so the pipeline, logging, and explanation template remain testable without API cost.",
        "",
        "## Gray-Zone Band",
        "",
        f"- Lower bound: `{LOWER_GRAY_ZONE:.2f}`",
        f"- Upper bound: `{UPPER_GRAY_ZONE:.2f}`",
        f"- Rows evaluated: `{summary['total_rows']}`",
        f"- Rows escalated: `{summary['gray_zone_rows']}` ({gray_rate:.1%})",
        f"- Errors inside gray zone after tiebreaking: `{summary['gray_zone_errors']}` ({error_rate:.1%})",
        "",
        "## Escalation Logging",
        "",
        "Every escalated pair records name A, name B, baseline score, convention-aware score, final score, rule, explanation, latency, and estimated cost.",
        "The local tiebreaker uses `estimated_cost_usd=0.0`; a future LLM-backed version can fill this with real token cost.",
        "",
        "## Sample Explanations",
        "",
        "| Family | Pair | Rule | Decision | Explanation |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in samples:
        label = "match" if row["decision"] else "no match"
        pair = f"{row['name_a']} vs {row['name_b']}"
        explanation = str(row["explanation"]).replace("|", "/")
        lines.append(f"| {row['family']} | {pair} | {row['rule']} | {label} | {explanation} |")
    lines.append("")
    return "\n".join(lines)


def write_report(path: Path = DEFAULT_REPORT_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(build_report(), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    output_path = Path(args[0]) if args else DEFAULT_REPORT_PATH
    write_report(output_path)
    print(f"Wrote Week 7 report to {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
