"""Origin-aware name matcher built on top of the Week 2 baseline.

The matcher uses structural signals from the rules-first detector. It does not
infer nationality, race, ethnicity, birthplace, identity, or culture.
"""

from __future__ import annotations

from dataclasses import dataclass
import sys

from rapidfuzz import fuzz

from src.name_origin.baseline_matcher import DEFAULT_MATCH_THRESHOLD, normalize_name, score_pair
from src.name_origin.convention_detector import detect_convention
from src.name_origin.name_frequency_priors import describe_prior, is_common_given_name, is_common_surname
from src.name_origin.nickname_aliases import canonical_nickname, load_nickname_aliases
from src.name_origin.transliteration_aliases import transliteration_score


NICKNAMES = load_nickname_aliases()
PARTICLES = {"al", "da", "de", "del", "della", "der", "di", "du", "la", "le", "van", "von"}
PATRONYMIC_MARKERS = {"bin", "ibn", "bint", "bt"}
SLAVIC_PATRONYMIC_SUFFIXES = ("ovich", "evich", "ovna", "evna", "ich")
ROMANIZATION_ALIASES = {
    "chang": "zhang",
    "hasan": "hassan",
    "hashem": "hashim",
    "chou": "zhou",
    "chow": "zhou",
    "hsiao": "xiao",
    "rongfa": "runfa",
    "wei": "wai",
    "yu": "yue",
}
SMART_MATCH_THRESHOLD = 0.84


@dataclass(frozen=True)
class ConventionAwareMatchResult:
    """Convention-aware match decision for a pair of names."""

    name_a: str
    name_b: str
    baseline_score: float
    baseline_decision: bool
    score: float
    decision: bool
    threshold: float
    rule: str
    explanation: str
    families_a: list[str]
    families_b: list[str]


def _tokens(name: str) -> list[str]:
    return normalize_name(name).split()


def _without_particles(tokens: list[str]) -> list[str]:
    return [token for token in tokens if token not in PARTICLES]


def _has_particle(tokens: list[str]) -> bool:
    return any(token in PARTICLES for token in tokens)


def _without_patronymic_markers(tokens: list[str]) -> list[str]:
    return [token for token in tokens if token not in PATRONYMIC_MARKERS]


def _canonical_nickname(token: str) -> str:
    return canonical_nickname(token)


def _canonical_tokens(tokens: list[str]) -> list[str]:
    return [_canonical_nickname(token) for token in tokens]


def _canonical_romanized_token(token: str) -> str:
    return ROMANIZATION_ALIASES.get(token, token)


def _canonical_romanized_tokens(tokens: list[str]) -> list[str]:
    return [_canonical_romanized_token(token) for token in tokens]


def _token_set_score(tokens_a: list[str], tokens_b: list[str]) -> float:
    return fuzz.token_set_ratio(" ".join(tokens_a), " ".join(tokens_b)) / 100.0


def _first_and_last(tokens: list[str]) -> tuple[str, str] | None:
    if len(tokens) < 2:
        return None
    return tokens[0], tokens[-1]


def _same_initial(initial_token: str, expanded_token: str) -> bool:
    return bool(initial_token) and bool(expanded_token) and initial_token[0] == expanded_token[0]


def _initial_expansion_score(tokens_a: list[str], tokens_b: list[str]) -> float | None:
    if len(tokens_a) == len(tokens_b) and tokens_a:
        aligned = all(
            token_a == token_b
            or (len(token_a) == 1 and _same_initial(token_a, token_b))
            or (len(token_b) == 1 and _same_initial(token_b, token_a))
            for token_a, token_b in zip(tokens_a, tokens_b)
        )
        if aligned:
            return 0.93

    short, long = (tokens_a, tokens_b) if len(tokens_a) <= len(tokens_b) else (tokens_b, tokens_a)
    if not short or not long:
        return None
    if len(short) > len(long):
        return None

    long_index = 0
    for short_token in short:
        matched = False
        while long_index < len(long):
            long_token = long[long_index]
            long_index += 1
            if short_token == long_token or (len(short_token) == 1 and _same_initial(short_token, long_token)):
                matched = True
                break
        if not matched:
            return None
    return 0.91


def _family_name_first_score(tokens_a: list[str], tokens_b: list[str]) -> float | None:
    if len(tokens_a) != len(tokens_b):
        return None
    if tokens_a == list(reversed(tokens_b)):
        return 0.96
    if len(tokens_a) >= 3 and tokens_a[1:] + tokens_a[:1] == tokens_b:
        return 0.94
    if len(tokens_b) >= 3 and tokens_b[1:] + tokens_b[:1] == tokens_a:
        return 0.94
    return None


def _compound_surname_score(tokens_a: list[str], tokens_b: list[str]) -> float | None:
    if not tokens_a or not tokens_b:
        return None
    shared = set(tokens_a) & set(tokens_b)
    if tokens_a[0] == tokens_b[0] and len(shared) >= 3:
        return 0.90
    if tokens_a[0] == tokens_b[0]:
        longer, shorter = (tokens_a, tokens_b) if len(tokens_a) >= len(tokens_b) else (tokens_b, tokens_a)
        if len(longer) >= 3 and len(shorter) >= 2:
            aligned = all(
                short == long
                or (len(short) == 1 and _same_initial(short, long))
                or (len(long) == 1 and _same_initial(long, short))
                for short, long in zip(shorter, longer)
            )
            if aligned:
                return 0.92
    return None


def _is_slavic_patronymic(token: str) -> bool:
    return len(token) > 5 and token.endswith(SLAVIC_PATRONYMIC_SUFFIXES)


def _optional_middle_patronymic_score(tokens_a: list[str], tokens_b: list[str]) -> float | None:
    longer, shorter = (tokens_a, tokens_b) if len(tokens_a) >= len(tokens_b) else (tokens_b, tokens_a)
    if len(longer) != 3 or len(shorter) != 2:
        return None
    if longer[0] == shorter[0] and longer[-1] == shorter[-1] and _is_slavic_patronymic(longer[1]):
        return 0.93
    return None


def _origin_pattern_label(rule: str) -> str:
    labels = {
        "initial_expansion": "initial expansion",
        "nickname_normalization": "nickname normalization",
        "romanization_variant": "romanization variant",
        "family_name_order": "family-name order",
        "particle_folding": "surname particle handling",
        "patronymic_marker_folding": "patronymic marker handling",
        "optional_patronymic_middle": "optional patronymic middle-name handling",
        "compound_surname_overlap": "compound surname handling",
        "transliteration_alias": "cross-script alias handling",
    }
    return labels.get(rule, rule.replace("_", " "))


def _apply_origin_signal(
    score: float,
    rule: str,
    explanation: str,
    candidate_score: float | None,
    candidate_rule: str,
    raised_explanation: str,
    confirmed_explanation: str,
) -> tuple[float, str, str]:
    if candidate_score is None or candidate_score < SMART_MATCH_THRESHOLD:
        return score, rule, explanation
    if candidate_score > score:
        return candidate_score, candidate_rule, raised_explanation
    if rule == "baseline":
        return score, candidate_rule, confirmed_explanation
    return score, rule, explanation


def _negative_token_overlap_guard(
    tokens_a: list[str], tokens_b: list[str], baseline_score: float
) -> str | None:
    name_a = _first_and_last(tokens_a)
    name_b = _first_and_last(tokens_b)
    if not name_a or not name_b:
        return None

    first_a, last_a = name_a
    first_b, last_b = name_b

    if len(first_a) == 1 and _same_initial(first_a, first_b):
        return None
    if len(first_b) == 1 and _same_initial(first_b, first_a):
        return None

    if last_a == last_b and _canonical_nickname(first_a) != _canonical_nickname(first_b):
        surname_prior = describe_prior(last_a, "surname")
        if surname_prior:
            return f"shared common surname ({surname_prior}) but different given-name signal"
        return "shared surname but different given-name signal"

    if first_a == first_b and last_a != last_b and len(tokens_a) == 2 and len(tokens_b) == 2:
        given_prior = describe_prior(first_a, "given")
        surname_a_prior = is_common_surname(last_a)
        surname_b_prior = is_common_surname(last_b)
        if given_prior and (surname_a_prior or surname_b_prior):
            return f"shared common given name ({given_prior}) but different public-surname tokens"
        if is_common_given_name(first_a):
            return "shared common given name but different final surname token"
        return "shared given name but different final surname token"

    if last_a in last_b or last_b in last_a:
        return None

    particle_folded_score = _token_set_score(_without_particles(tokens_a), _without_particles(tokens_b))
    if (
        first_a == first_b
        and last_a != last_b
        and (_has_particle(tokens_a) or _has_particle(tokens_b))
        and baseline_score < 0.93
        and particle_folded_score < DEFAULT_MATCH_THRESHOLD
    ):
        return "shared given name and particle structure but different surname token"

    return None


def score_pair_convention_aware(name_a: str, name_b: str) -> ConventionAwareMatchResult:
    """Score a pair using baseline plus origin-aware structural rules."""
    baseline = score_pair(name_a, name_b)
    detection_a = detect_convention(name_a)
    detection_b = detect_convention(name_b)
    tokens_a = _tokens(name_a)
    tokens_b = _tokens(name_b)

    score = baseline.score
    rule = "baseline"
    explanation = "Used origin-blind baseline score."
    decision_override: bool | None = None

    has_initial_token = any(len(token) == 1 for token in tokens_a + tokens_b)
    if has_initial_token:
        score, rule, explanation = _apply_origin_signal(
            score,
            rule,
            explanation,
            _initial_expansion_score(tokens_a, tokens_b),
            "initial_expansion",
            "Raised score because initials align with expanded tokens.",
            "Confirmed match evidence because initials align with expanded tokens.",
        )

    transliterated = None
    if detection_a.needs_transliteration or detection_b.needs_transliteration:
        transliterated = transliteration_score(name_a, name_b)
    if transliterated and transliterated.score > score and transliterated.score >= SMART_MATCH_THRESHOLD:
        score = transliterated.score
        rule = "transliteration_alias"
        explanation = transliterated.explanation

    nickname_score = _token_set_score(_canonical_tokens(tokens_a), _canonical_tokens(tokens_b))
    nickname_changed = _canonical_tokens(tokens_a) != tokens_a or _canonical_tokens(tokens_b) != tokens_b
    if nickname_changed:
        score, rule, explanation = _apply_origin_signal(
            score,
            rule,
            explanation,
            nickname_score,
            "nickname_normalization",
            "Raised score after normalizing common nickname variants.",
            "Confirmed match evidence after normalizing common nickname variants.",
        )

    romanized_tokens_a = _canonical_romanized_tokens(tokens_a)
    romanized_tokens_b = _canonical_romanized_tokens(tokens_b)
    romanized_score = _token_set_score(romanized_tokens_a, romanized_tokens_b)
    romanization_changed = romanized_tokens_a != tokens_a or romanized_tokens_b != tokens_b
    if romanization_changed:
        score, rule, explanation = _apply_origin_signal(
            score,
            rule,
            explanation,
            romanized_score,
            "romanization_variant",
            "Raised score after normalizing known romanization variants.",
            "Confirmed match evidence after normalizing known romanization variants.",
        )

    score, rule, explanation = _apply_origin_signal(
        score,
        rule,
        explanation,
        _family_name_first_score(tokens_a, tokens_b),
        "family_name_order",
        "Raised score because tokens match after family/given order reversal.",
        "Confirmed match evidence because the same tokens fit family/given order reversal.",
    )

    patronymic_tokens_a = _without_patronymic_markers(romanized_tokens_a)
    patronymic_tokens_b = _without_patronymic_markers(romanized_tokens_b)
    patronymic_score = _token_set_score(patronymic_tokens_a, patronymic_tokens_b)
    has_patronymic_signal = detection_a.has_patronymic_marker or detection_b.has_patronymic_marker
    if has_patronymic_signal:
        score, rule, explanation = _apply_origin_signal(
            score,
            rule,
            explanation,
            patronymic_score,
            "patronymic_marker_folding",
            "Raised score after folding patronymic markers.",
            "Confirmed match evidence after folding patronymic markers.",
        )

    particle_score = _token_set_score(_without_particles(tokens_a), _without_particles(tokens_b))
    if detection_a.has_particle or detection_b.has_particle:
        score, rule, explanation = _apply_origin_signal(
            score,
            rule,
            explanation,
            particle_score,
            "particle_folding",
            "Raised score after folding name particles.",
            "Confirmed match evidence after folding name particles.",
        )

    score, rule, explanation = _apply_origin_signal(
        score,
        rule,
        explanation,
        _optional_middle_patronymic_score(tokens_a, tokens_b),
        "optional_patronymic_middle",
        "Raised score because the middle patronymic can be optional while given and surname tokens align.",
        "Confirmed match evidence because the middle patronymic can be optional while given and surname tokens align.",
    )

    score, rule, explanation = _apply_origin_signal(
        score,
        rule,
        explanation,
        _compound_surname_score(tokens_a, tokens_b),
        "compound_surname_overlap",
        "Raised score because given name and compound surname tokens overlap.",
        "Confirmed match evidence because given name and compound surname tokens overlap.",
    )

    guard = None
    if not detection_a.needs_transliteration and not detection_b.needs_transliteration:
        guard = _negative_token_overlap_guard(tokens_a, tokens_b, baseline.score)
    if guard and baseline.decision and rule == "baseline":
        reason = guard
        decision_override = False
        rule = "token_role_guard"
        explanation = f"Kept the baseline score, but changed the decision to no match because the pair has {reason}."

    rounded_score = round(score, 4)
    decision = decision_override if decision_override is not None else rounded_score >= SMART_MATCH_THRESHOLD
    return ConventionAwareMatchResult(
        name_a=name_a,
        name_b=name_b,
        baseline_score=baseline.score,
        baseline_decision=baseline.decision,
        score=rounded_score,
        decision=decision,
        threshold=SMART_MATCH_THRESHOLD,
        rule=rule,
        explanation=explanation,
        families_a=detection_a.detected_families,
        families_b=detection_b.detected_families,
    )


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if len(args) != 2:
        print('Usage: python3 -m src.name_origin.convention_aware_matcher "Name A" "Name B"')
        return 2

    result = score_pair_convention_aware(args[0], args[1])
    label = "Match" if result.decision else "No match"
    baseline_label = "Match" if result.baseline_decision else "No match"
    print(f"{label}: {result.score:.2f} ({result.rule})")
    print(f"baseline: {baseline_label} {result.baseline_score:.2f}")
    print(f"families A: {', '.join(result.families_a)}")
    print(f"families B: {', '.join(result.families_b)}")
    print(f"explanation: {result.explanation}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
