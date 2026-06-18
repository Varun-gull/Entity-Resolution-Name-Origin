"""Small transliteration alias layer for cross-script name matching.

These aliases describe known text variants used in the project datasets. They
do not infer nationality, ethnicity, culture, identity, or birthplace.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product

from rapidfuzz import fuzz

from src.name_origin.baseline_matcher import normalize_name


TRANSLITERATION_ALIASES = {
    "ألبرت": {"albert"},
    "أينشتاين": {"einstein"},
    "अल्बर्ट": {"albert"},
    "आइंस्टीन": {"einstein"},
    "阿尔伯特": {"albert"},
    "爱因斯坦": {"einstein"},
    "习近平": {"xi jinping"},
    "習近平": {"xi jinping"},
    "Си": {"xi"},
    "Цзиньпин": {"jinping"},
    "शी": {"xi"},
    "जिनपिंग": {"jinping"},
    "Владимир": {"vladimir"},
    "Владимирович": {"vladimirovich"},
    "Путин": {"putin"},
    "فلاديمير": {"vladimir"},
    "بوتين": {"putin"},
    "弗拉基米尔": {"vladimir"},
    "普京": {"putin"},
    "नरेन्द्र": {"narendra"},
    "दामोदरदास": {"damodardas"},
    "मोदी": {"modi"},
    "नमो": {"namo", "narendra modi"},
    "纳伦德拉": {"narendra"},
    "莫迪": {"modi"},
    "贝利": {"pele"},
    "Майкл": {"michael"},
    "Джексон": {"jackson"},
    "迈克尔": {"michael"},
    "杰克逊": {"jackson"},
    "مايكل": {"michael"},
    "جوزيف": {"joseph"},
    "جاكسون": {"jackson"},
    "Мария": {"maria", "marie"},
    "Склодовская": {"sklodowska"},
    "Кюри": {"curie"},
    "Марк": {"mark"},
    "Твен": {"twain"},
    "马克": {"mark"},
    "吐温": {"twain"},
}

PHRASE_ALIASES = {
    "edson arantes do nascimento": {"pele"},
    "samuel langhorne clemens": {"mark twain"},
}


@dataclass(frozen=True)
class TransliterationMatch:
    score: float
    forms_a: list[str]
    forms_b: list[str]
    explanation: str


def _split_cross_script_text(text: str) -> list[str]:
    normalized = []
    token = []
    for char in text:
        if char.isalnum():
            token.append(char)
        else:
            if token:
                normalized.append("".join(token))
                token = []
    if token:
        normalized.append("".join(token))
    return normalized


def _token_aliases(token: str) -> set[str]:
    aliases = {normalize_name(token)}
    aliases.update(TRANSLITERATION_ALIASES.get(token, set()))
    return {alias for alias in aliases if alias}


def transliterated_forms(text: str) -> list[str]:
    """Return conservative romanized forms for a name string."""
    base = normalize_name(text)
    forms = {base} if base else set()

    phrase_aliases = PHRASE_ALIASES.get(base, set())
    forms.update(phrase_aliases)

    raw_tokens = _split_cross_script_text(text)
    if raw_tokens:
        token_alias_groups = [_token_aliases(token) for token in raw_tokens]
        for choice in product(*token_alias_groups):
            joined = normalize_name(" ".join(choice))
            if joined:
                forms.add(joined)

    return sorted(forms)


def transliteration_score(name_a: str, name_b: str) -> TransliterationMatch:
    """Score two names after expanding conservative transliteration aliases."""
    forms_a = transliterated_forms(name_a)
    forms_b = transliterated_forms(name_b)
    best = 0.0
    for form_a in forms_a:
        for form_b in forms_b:
            best = max(best, fuzz.token_set_ratio(form_a, form_b) / 100.0)

    return TransliterationMatch(
        score=round(best, 4),
        forms_a=forms_a,
        forms_b=forms_b,
        explanation="Compared conservative romanized aliases for cross-script names.",
    )
