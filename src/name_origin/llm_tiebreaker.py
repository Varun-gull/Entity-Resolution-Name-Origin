"""Gray-zone escalation pipeline for ambiguous name-pair decisions.

This uses a local Ollama model for gray-zone cases when available, with a
deterministic fallback so the pipeline remains fully runnable without network
or paid API dependencies.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import sys
import time
from urllib import error, request

from src.name_origin.convention_aware_matcher import ConventionAwareMatchResult, score_pair_convention_aware


LOWER_GRAY_ZONE = 0.74
UPPER_GRAY_ZONE = 0.88
DEFAULT_LOG_PATH = Path("logs/llm_tiebreaker_escalations.jsonl")
DEFAULT_OLLAMA_HOST = "http://localhost:11434"
DEFAULT_OLLAMA_MODEL = "qwen2.5-coder:7b"
STRUCTURAL_MATCH_RULES = {
    "initial_expansion",
    "nickname_normalization",
    "family_name_order",
    "particle_folding",
    "patronymic_marker_folding",
    "transliteration_alias",
    "compound_surname_overlap",
}
FORBIDDEN_EXPLANATION_TERMS = {
    "race",
    "ethnicity",
    "ethnic",
    "nationality",
    "national",
    "culture",
    "cultural",
    "western",
    "eastern",
    "asian",
    "african",
    "european",
    "arab",
    "hispanic",
    "latino",
    "birthplace",
    "background",
}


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
    reviewer: str = "deterministic"
    model: str = "local_rules"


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
    if result.rule in STRUCTURAL_MATCH_RULES:
        score = max(result.score, UPPER_GRAY_ZONE + 0.03)
        return True, min(score, 0.98), "Escalated review accepted the match because the structural rule explains the difference."

    if result.rule == "token_role_guard":
        return False, min(result.score, LOWER_GRAY_ZONE - 0.05), "Escalated review rejected the match because shared tokens play different name roles."

    return False, min(result.score, LOWER_GRAY_ZONE - 0.01), (
        "Escalated review rejected the match because the score is ambiguous "
        "and no specific name-pattern rule explains the similarity."
    )


def _prompt_for_result(result: ConventionAwareMatchResult) -> str:
    evidence = "\n".join(f"- {item}" for item in _evidence_for_result(result))
    forbidden_terms = ", ".join(sorted(FORBIDDEN_EXPLANATION_TERMS))
    return f"""
You are reviewing an ambiguous entity-resolution name match.

Task:
Decide whether Name A and Name B likely refer to the same person based only on name structure evidence.

Important guardrails:
- Do not infer race, ethnicity, nationality, culture, birthplace, identity, or personal background.
- Discuss only name strings, detected structure, scores, and matching rules.
- Do not use these terms in your explanation or evidence: {forbidden_terms}.
- Return JSON only.

Name A: {result.name_a}
Name B: {result.name_b}

Evidence:
{evidence}

Return this exact JSON shape:
{{
  "decision": "match" or "no_match",
  "confidence": number from 0.0 to 1.0,
  "explanation": "one concise customer-facing sentence",
  "evidence_used": ["short evidence item", "short evidence item"]
}}
""".strip()


def _parse_ollama_json(text: str) -> tuple[bool, float, str, list[str]]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`").strip()
        if cleaned.startswith("json"):
            cleaned = cleaned[4:].strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1:
        cleaned = cleaned[start : end + 1]
    data = json.loads(cleaned)
    decision_text = str(data["decision"]).strip().lower()
    if decision_text not in {"match", "no_match"}:
        raise ValueError("decision must be match or no_match")
    confidence = max(0.0, min(1.0, float(data["confidence"])))
    explanation = str(data["explanation"]).strip()
    evidence_used = [str(item).strip() for item in data.get("evidence_used", []) if str(item).strip()]
    return decision_text == "match", confidence, explanation, evidence_used


def _validate_ollama_review(
    result: ConventionAwareMatchResult,
    decision: bool,
    explanation: str,
    evidence_used: list[str],
) -> None:
    review_text = " ".join([explanation, *evidence_used]).lower()
    forbidden_terms = sorted(term for term in FORBIDDEN_EXPLANATION_TERMS if term in review_text)
    if forbidden_terms:
        raise ValueError(f"Ollama response used out-of-scope terms: {', '.join(forbidden_terms)}")
    if result.rule == "token_role_guard" and decision:
        raise ValueError("Ollama response contradicted the token-role false-positive guard")
    if result.rule not in STRUCTURAL_MATCH_RULES and decision:
        raise ValueError("Ollama response accepted a match without a specific structural rule")


def _ollama_tiebreak(
    result: ConventionAwareMatchResult,
    model: str,
    host: str,
    timeout_seconds: float = 20.0,
) -> tuple[bool, float, str, list[str]]:
    payload = {
        "model": model,
        "prompt": _prompt_for_result(result),
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0.0,
            "num_predict": 220,
        },
    }
    body = json.dumps(payload).encode("utf-8")
    api_request = request.Request(
        f"{host.rstrip('/')}/api/generate",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with request.urlopen(api_request, timeout=timeout_seconds) as response:
        response_data = json.loads(response.read().decode("utf-8"))
    decision, confidence, explanation, evidence_used = _parse_ollama_json(response_data["response"])
    if not explanation:
        raise ValueError("Ollama response explanation was empty")
    _validate_ollama_review(result, decision, explanation, evidence_used)
    return decision, confidence, explanation, evidence_used


def explain_tiebreaker_decision(result: ConventionAwareMatchResult, decision: bool, score: float) -> str:
    label = "match" if decision else "no match"
    return (
        f"Gray-zone tiebreaker recommends {label} at {score:.2f}. "
        f"It reviewed the baseline score ({result.baseline_score:.2f}), "
        f"the convention-aware score ({result.score:.2f}), and the applied rule ({result.rule})."
    )


def review_pair(
    name_a: str,
    name_b: str,
    log_path: Path | None = DEFAULT_LOG_PATH,
    use_ollama: bool = True,
    ollama_model: str | None = None,
    ollama_host: str | None = None,
) -> TiebreakerDecision:
    """Score a pair and escalate gray-zone cases."""
    started = time.perf_counter()
    result = score_pair_convention_aware(name_a, name_b)
    evidence = _evidence_for_result(result)
    reviewer = "deterministic"
    model = "local_rules"

    escalated = is_gray_zone(result.score)
    if escalated:
        requested_model = ollama_model or os.getenv("OLLAMA_TIEBREAKER_MODEL", DEFAULT_OLLAMA_MODEL)
        host = ollama_host or os.getenv("OLLAMA_HOST", DEFAULT_OLLAMA_HOST)
        if use_ollama:
            try:
                decision, score, rationale, llm_evidence = _ollama_tiebreak(result, requested_model, host)
                explanation = f"{explain_tiebreaker_decision(result, decision, score)} Local LLM review: {rationale}"
                evidence.extend(f"Local LLM evidence: {item}" for item in llm_evidence)
                reviewer = "ollama"
                model = requested_model
            except (OSError, TimeoutError, ValueError, KeyError, json.JSONDecodeError, error.URLError):
                decision, score, rationale = _deterministic_tiebreak(result)
                explanation = f"{explain_tiebreaker_decision(result, decision, score)} {rationale}"
                evidence.append(
                    "Local LLM fallback: deterministic review used because the local model was unavailable or outside guardrails."
                )
        else:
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
        evidence=evidence,
        reviewer=reviewer,
        model=model,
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
    print(f"reviewer: {decision.reviewer}")
    print(f"model: {decision.model}")
    print(f"rule: {decision.rule}")
    print(f"latency_ms: {decision.latency_ms:.3f}")
    print(f"estimated_cost_usd: {decision.estimated_cost_usd:.2f}")
    print(f"explanation: {decision.explanation}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
