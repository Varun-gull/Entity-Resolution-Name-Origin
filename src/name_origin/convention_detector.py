"""Rules-first detector for name-structure signals.

The detector describes name strings, not people. It does not infer nationality,
race, ethnicity, identity, birthplace, or culture.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
import sys

from src.name_origin.baseline_matcher import normalize_name
from src.name_origin.script_detection import detect_script


PARTICLES = {
    "al",
    "da",
    "de",
    "del",
    "della",
    "der",
    "di",
    "du",
    "la",
    "le",
    "van",
    "von",
    "bin",
    "ibn",
    "bint",
}
MULTI_TOKEN_PARTICLES = {
    ("de", "la"),
    ("del", "carmen"),
    ("van", "der"),
    ("van", "de"),
}
PATRONYMIC_MARKERS = {"bin", "ibn", "bint", "bt"}
B_PATRONYMIC_ABBREVIATION_RE = re.compile(r"\bb\.", re.IGNORECASE)
INITIAL_RE = re.compile(r"^[a-z]\.?$")
INITIAL_SEQUENCE_RE = re.compile(r"\b(?:[A-Za-z]\.\s*){2,}")
HYPHEN_RE = re.compile(r"[A-Za-z]+-[A-Za-z]+")
COMMA_RE = re.compile(r",")


@dataclass(frozen=True)
class ConventionDetection:
    """Detected name-structure signals for one name string."""

    input_text: str
    normalized_text: str
    dominant_script: str
    scripts: dict[str, int]
    has_multiple_scripts: bool
    needs_transliteration: bool
    token_count: int
    has_initials: bool
    has_particle: bool
    has_patronymic_marker: bool
    has_hyphenated_token: bool
    has_comma_order: bool
    is_mononym: bool
    possible_family_name_first: bool
    detected_families: list[str]
    explanation: str


def _tokens(normalized_text: str) -> list[str]:
    return [token for token in normalized_text.split() if token]


def _has_particle(tokens: list[str]) -> bool:
    if any(token in PARTICLES for token in tokens):
        return True
    pairs = set(zip(tokens, tokens[1:]))
    return bool(pairs & MULTI_TOKEN_PARTICLES)


def _has_initials(original_text: str, tokens: list[str]) -> bool:
    return bool(INITIAL_SEQUENCE_RE.search(original_text)) or any(
        INITIAL_RE.match(token) for token in tokens
    )


def _possible_family_name_first(tokens: list[str], dominant_script: str) -> bool:
    if dominant_script in {"Han", "Hangul", "Hiragana", "Katakana"}:
        return True
    return len(tokens) == 2 and tokens[0] in {
        "chen",
        "chang",
        "kim",
        "lee",
        "li",
        "liu",
        "park",
        "tanaka",
        "wang",
        "xi",
        "zhang",
        "zhao",
    }


def detect_convention(name: str) -> ConventionDetection:
    """Detect convention-relevant structural signals in a name string."""
    normalized = normalize_name(name)
    tokens = _tokens(normalized)
    script = detect_script(name)

    has_patronymic_marker = any(token in PATRONYMIC_MARKERS for token in tokens) or bool(
        B_PATRONYMIC_ABBREVIATION_RE.search(name)
    )
    has_initials = _has_initials(name, tokens)
    if has_patronymic_marker and len(tokens) >= 3:
        has_initials = False
    has_particle = _has_particle(tokens)
    has_hyphenated_token = bool(HYPHEN_RE.search(name))
    has_comma_order = bool(COMMA_RE.search(name))
    is_mononym = len(tokens) == 1
    needs_transliteration = script.dominant_script not in {"Latin", "Unknown"}
    possible_family_name_first = _possible_family_name_first(tokens, script.dominant_script)

    families = []
    if has_initials:
        families.append("initial_based")
    if has_patronymic_marker:
        families.append("patronymic_marker")
    if has_particle:
        families.append("particle")
    if has_hyphenated_token:
        families.append("hyphenated_or_compound_surname")
    if has_comma_order:
        families.append("surname_first_comma_order")
    if is_mononym:
        families.append("mononym")
    if possible_family_name_first:
        families.append("possible_family_name_first")
    if needs_transliteration or script.has_multiple_scripts:
        families.append("script_or_transliteration")
    if not families:
        families.append("western_given_surname_candidate")

    explanation = _build_explanation(
        script.dominant_script,
        has_initials,
        has_particle,
        has_patronymic_marker,
        has_hyphenated_token,
        has_comma_order,
        is_mononym,
        possible_family_name_first,
        needs_transliteration,
    )

    return ConventionDetection(
        input_text=name,
        normalized_text=normalized,
        dominant_script=script.dominant_script,
        scripts=script.script_counts,
        has_multiple_scripts=script.has_multiple_scripts,
        needs_transliteration=needs_transliteration,
        token_count=len(tokens),
        has_initials=has_initials,
        has_particle=has_particle,
        has_patronymic_marker=has_patronymic_marker,
        has_hyphenated_token=has_hyphenated_token,
        has_comma_order=has_comma_order,
        is_mononym=is_mononym,
        possible_family_name_first=possible_family_name_first,
        detected_families=families,
        explanation=explanation,
    )


def _build_explanation(
    dominant_script: str,
    has_initials: bool,
    has_particle: bool,
    has_patronymic_marker: bool,
    has_hyphenated_token: bool,
    has_comma_order: bool,
    is_mononym: bool,
    possible_family_name_first: bool,
    needs_transliteration: bool,
) -> str:
    signals = [f"dominant script is {dominant_script}"]
    if has_initials:
        signals.append("contains initials")
    if has_particle:
        signals.append("contains a name particle")
    if has_patronymic_marker:
        signals.append("contains a patronymic marker")
    if has_hyphenated_token:
        signals.append("contains a hyphenated token")
    if has_comma_order:
        signals.append("uses comma-separated surname-first formatting")
    if is_mononym:
        signals.append("has one normalized token")
    if possible_family_name_first:
        signals.append("may use family-name-first ordering")
    if needs_transliteration:
        signals.append("may need transliteration before Latin-script matching")
    return "; ".join(signals) + "."


def main(argv: list[str] | None = None) -> int:
    names = argv if argv is not None else sys.argv[1:]
    if not names:
        names = [
            "Anna van der Berg",
            "Mohammed bin Salman",
            "R. Madhavan",
            "Xi Jinping",
            "Мария Склодовская-Кюри",
        ]

    for name in names:
        result = detect_convention(name)
        print(f"{name}")
        print(f"  families: {', '.join(result.detected_families)}")
        print(f"  explanation: {result.explanation}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
