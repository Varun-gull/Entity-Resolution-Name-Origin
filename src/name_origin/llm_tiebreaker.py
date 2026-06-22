"""Gray-zone escalation pipeline for ambiguous name-pair decisions.

This is a local deterministic stand-in for an LLM tiebreaker. It creates the
same interface, logs, and explanation shape that an LLM-backed version would
use later, without requiring a paid API or network dependency.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import json
from pathlib import Path
import sys
import time

from src.name_origin.convention_aware_matcher import ConventionAwareMatchResult, score_pair_convention_aware


LOWER_GRAY_ZONE = 0.74
UPPER_GRAY_ZONE = 0.88
DEFAULT_LOG_PATH = Path("logs/llm_tiebreaker_escalations.jsonl")


@dataclass(frozen=True)
class TiebreakerDecision:
    """Decision returned by the gray-zone tiebreaker."""

    name_a: str
    name_b: str
    escalated: bool
    decision: bool
    score: float
    baseline_score: float
    smart_score: float
    rule: str
    explanation: str
    latency_ms: float
    estimated_cost_usd: float
    evidence: list[str] = field(default_factory=list)


def is_gray_zone(score: float, lower: float = LOWER_GRAY_ZONE, upper: float = UPPER_GRAY_ZONE) -> bool:
    """Return whether a smart score should be escalated."""
    return lower <= score <= upper


def _evidence_for_result(result: ConventionAwareMatchResult) -> list[str]:
    evidence = [
        f"Convention-aware rule: {result.rule}",
        f"Baseline score: {result.baseline_score:.2f}",
        f"Convention-aware score: {result.score:.2f}",
    ]
    if result.families_a:
        evidence.append(f"Name A structure: {', '.join(result.families_a)}")
    if result.families_b:
        evidence.append(f"Name B structure: {', '.join(result.families_b)}")
    evidence.append(result.explanation)
    return evidence


def _deterministic_tiebreak(result: ConventionAwareMatchResult) -> tuple[bool, float, str]:
    """Mimic an LLM review with explicit, auditable rules."""
    if result.rule in {
        "initial_expansion",
        "nickname_normalization",
        "family_name_order",
        "particle_folding",
        "patronymic_marker_folding",
        "transliteration_alias",
        "compound_surname_overlap",
    }:
        score = max(result.score, UPPER_GRAY_ZONE + 0.03)
        return True, min(score, 0.98), "Escalated review accepted the match because the structural rule explains the difference."

    if result.rule == "token_role_guard":
        return False, min(result.score, LOWER_GRAY_ZONE - 0.05), "Escalated review rejected the match because shared tokens play different name roles."

    return False, min(result.score, LOWER_GRAY_ZONE - 0.01), (
        "Escalated review rejected the match because the score is ambiguous "
        "and no specific name-pattern rule explains the similarity."
    )


def explain_tiebreaker_decision(result: ConventionAwareMatchResult, decision: bool, score: float) -> str:
    label = "match" if decision else "no match"
    return (
        f"Gray-zone tiebreaker recommends {label} at {score:.2f}. "
        f"It reviewed the baseline score ({result.baseline_score:.2f}), "
        f"the convention-aware score ({result.score:.2f}), and the applied rule ({result.rule})."
    )


def review_pair(name_a: str, name_b: str, log_path: Path | None = DEFAULT_LOG_PATH) -> TiebreakerDecision:
    """Score a pair and escalate gray-zone cases."""
    started = time.perf_counter()
    result = score_pair_convention_aware(name_a, name_b)

    escalated = is_gray_zone(result.score)
    if escalated:
        decision, score, rationale = _deterministic_tiebreak(result)
        explanation = f"{explain_tiebreaker_decision(result, decision, score)} {rationale}"
    else:
        decision = result.decision
        score = result.score
        explanation = f"No escalation needed. The convention-aware score is outside the gray zone. {result.explanation}"

    latency_ms = round((time.perf_counter() - started) * 1000, 3)
    tiebreak = TiebreakerDecision(
        name_a=name_a,
        name_b=name_b,
        escalated=escalated,
        decision=decision,
        score=round(score, 4),
        baseline_score=result.baseline_score,
        smart_score=result.score,
        rule=result.rule,
        explanation=explanation,
        latency_ms=latency_ms,
        estimated_cost_usd=0.0,
        evidence=_evidence_for_result(result),
    )
    if log_path and escalated:
        log_escalation(tiebreak, log_path)
    return tiebreak


def log_escalation(decision: TiebreakerDecision, path: Path = DEFAULT_LOG_PATH) -> None:
    """Append an escalation record as JSONL."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as log_file:
        log_file.write(json.dumps(decision.__dict__, ensure_ascii=False, sort_keys=True) + "\n")


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if len(args) != 2:
        print('Usage: python3 -m src.name_origin.llm_tiebreaker "Name A" "Name B"')
        return 2
    decision = review_pair(args[0], args[1])
    label = "Match" if decision.decision else "No match"
    print(f"{label}: {decision.score:.2f}")
    print(f"escalated: {decision.escalated}")
    print(f"rule: {decision.rule}")
    print(f"latency_ms: {decision.latency_ms:.3f}")
    print(f"estimated_cost_usd: {decision.estimated_cost_usd:.2f}")
    print(f"explanation: {decision.explanation}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
