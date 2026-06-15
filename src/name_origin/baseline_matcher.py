"""Origin-blind baseline name matcher.

This module intentionally ignores naming-convention family. It gives Week 2 a
baseline that later convention-aware rules can beat.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
import sys

import jellyfish
from rapidfuzz import fuzz
from unidecode import unidecode


DEFAULT_MATCH_THRESHOLD = 0.84
_PUNCTUATION_RE = re.compile(r"[^a-z0-9\s]")
_SPACE_RE = re.compile(r"\s+")


@dataclass(frozen=True)
class BaselineMatchResult:
    """Baseline match decision for a pair of names."""

    name_a: str
    name_b: str
    normalized_a: str
    normalized_b: str
    score: float
    decision: bool
    threshold: float
    ratio_score: float
    token_sort_score: float
    token_set_score: float
    jaro_winkler_score: float
    metaphone_score: float


def normalize_name(name: str) -> str:
    """Normalize a name for origin-blind string and phonetic comparison."""
    folded = unidecode(name).lower()
    no_punctuation = _PUNCTUATION_RE.sub(" ", folded)
    return _SPACE_RE.sub(" ", no_punctuation).strip()


def _scaled_rapidfuzz_score(score: float) -> float:
    return score / 100.0


def _metaphone_score(name_a: str, name_b: str) -> float:
    encoded_a = [jellyfish.metaphone(token) for token in name_a.split()]
    encoded_b = [jellyfish.metaphone(token) for token in name_b.split()]
    encoded_a_text = " ".join(token for token in encoded_a if token)
    encoded_b_text = " ".join(token for token in encoded_b if token)

    if not encoded_a_text or not encoded_b_text:
        return 0.0
    return _scaled_rapidfuzz_score(fuzz.token_set_ratio(encoded_a_text, encoded_b_text))


def score_pair(name_a: str, name_b: str) -> BaselineMatchResult:
    """Score a pair of names without using convention labels."""
    normalized_a = normalize_name(name_a)
    normalized_b = normalize_name(name_b)

    if not normalized_a or not normalized_b:
        ratio_score = token_sort_score = token_set_score = jaro_winkler_score = metaphone = 0.0
    else:
        ratio_score = _scaled_rapidfuzz_score(fuzz.ratio(normalized_a, normalized_b))
        token_sort_score = _scaled_rapidfuzz_score(fuzz.token_sort_ratio(normalized_a, normalized_b))
        token_set_score = _scaled_rapidfuzz_score(fuzz.token_set_ratio(normalized_a, normalized_b))
        jaro_winkler_score = jellyfish.jaro_winkler_similarity(normalized_a, normalized_b)
        metaphone = _metaphone_score(normalized_a, normalized_b)

    score = max(ratio_score, token_sort_score, token_set_score, jaro_winkler_score, metaphone)
    return BaselineMatchResult(
        name_a=name_a,
        name_b=name_b,
        normalized_a=normalized_a,
        normalized_b=normalized_b,
        score=round(score, 4),
        decision=score >= DEFAULT_MATCH_THRESHOLD,
        threshold=DEFAULT_MATCH_THRESHOLD,
        ratio_score=round(ratio_score, 4),
        token_sort_score=round(token_sort_score, 4),
        token_set_score=round(token_set_score, 4),
        jaro_winkler_score=round(jaro_winkler_score, 4),
        metaphone_score=round(metaphone, 4),
    )


def main(argv: list[str] | None = None) -> int:
    """Score a name pair from the command line."""
    args = argv if argv is not None else sys.argv[1:]
    if len(args) != 2:
        print('Usage: python3 -m src.name_origin.baseline_matcher "Name A" "Name B"')
        return 2

    result = score_pair(args[0], args[1])
    label = "Match" if result.decision else "No match"
    print(f"{label}: {result.score:.2f}")
    print(f"normalized: {result.normalized_a!r} vs {result.normalized_b!r}")
    print(
        "components: "
        f"ratio={result.ratio_score:.2f}, "
        f"token_sort={result.token_sort_score:.2f}, "
        f"token_set={result.token_set_score:.2f}, "
        f"jaro_winkler={result.jaro_winkler_score:.2f}, "
        f"metaphone={result.metaphone_score:.2f}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
