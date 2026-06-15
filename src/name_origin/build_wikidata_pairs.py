"""Build a small supplemental real-name sample from Wikidata labels.

The controlled Week 2 benchmark is synthetic. This file adds a smaller
Wikidata-derived sample with labels and aliases from real entities, including
native-script labels. These rows are supplemental validation examples, not the
main benchmark.
"""

from __future__ import annotations

import csv
from pathlib import Path


OUTPUT_PATH = Path("data/wikidata_name_pairs.csv")
FIELDNAMES = [
    "pair_id",
    "source",
    "wikidata_qid",
    "variant_qid",
    "convention_family",
    "primary_name",
    "variant_name",
    "variant_language",
    "match_expected",
    "structural_note",
]


REAL_NAME_PAIRS = [
    ("wd-001", "Q937", "Q937", "transliteration_variants", "Albert Einstein", "Альберт Эйнштейн", "ru", True, "Wikidata Russian label for the same entity."),
    ("wd-002", "Q937", "Q937", "transliteration_variants", "Albert Einstein", "ألبرت أينشتاين", "ar", True, "Wikidata Arabic label for the same entity."),
    ("wd-003", "Q937", "Q937", "transliteration_variants", "Albert Einstein", "अल्बर्ट आइंस्टीन", "hi", True, "Wikidata Hindi label for the same entity."),
    ("wd-004", "Q937", "Q937", "chinese_romanization", "Albert Einstein", "阿尔伯特·爱因斯坦", "zh", True, "Wikidata Chinese label for the same entity."),
    ("wd-005", "Q937", "Q937", "particles", "Albert Einstein", "Einstein, Albert", "es", True, "Wikidata alias with surname-first order."),
    ("wd-006", "Q15031", "Q15031", "east_asian_family_first", "Xi Jinping", "习近平", "zh", True, "Wikidata Chinese label for the same entity."),
    ("wd-007", "Q15031", "Q15031", "east_asian_family_first", "Xi Jinping", "習近平", "ja", True, "Wikidata Japanese label uses Han characters for the same entity."),
    ("wd-008", "Q15031", "Q15031", "transliteration_variants", "Xi Jinping", "Си Цзиньпин", "ru", True, "Wikidata Russian label for the same entity."),
    ("wd-009", "Q15031", "Q15031", "transliteration_variants", "Xi Jinping", "शी जिनपिंग", "hi", True, "Wikidata Hindi label for the same entity."),
    ("wd-010", "Q7747", "Q7747", "slavic_patronymic", "Vladimir Putin", "Владимир Владимирович Путин", "ru", True, "Wikidata Russian label includes patronymic."),
    ("wd-011", "Q7747", "Q7747", "slavic_patronymic", "Vladimir Putin", "В. В. Путин", "ru", True, "Wikidata Russian alias uses initials plus surname."),
    ("wd-012", "Q7747", "Q7747", "transliteration_variants", "Vladimir Putin", "فلاديمير بوتين", "ar", True, "Wikidata Arabic label for the same entity."),
    ("wd-013", "Q7747", "Q7747", "chinese_romanization", "Vladimir Putin", "弗拉基米尔·普京", "zh", True, "Wikidata Chinese label for the same entity."),
    ("wd-014", "Q1058", "Q1058", "transliteration_variants", "Narendra Modi", "नरेन्द्र मोदी", "hi", True, "Wikidata Hindi label for the same entity."),
    ("wd-015", "Q1058", "Q1058", "transliteration_variants", "Narendra Modi", "नरेन्द्र दामोदरदास मोदी", "hi", True, "Wikidata Hindi alias includes full middle element."),
    ("wd-016", "Q1058", "Q1058", "transliteration_variants", "Narendra Modi", "नमो", "hi", True, "Wikidata Hindi alias is a short-form alias."),
    ("wd-017", "Q1058", "Q1058", "transliteration_variants", "Narendra Modi", "纳伦德拉·莫迪", "zh", True, "Wikidata Chinese label for the same entity."),
    ("wd-018", "Q12897", "Q12897", "mononym", "Pelé", "Pele", "en", True, "Wikidata English alias removes accent."),
    ("wd-019", "Q12897", "Q12897", "mononym", "Pelé", "Edson Arantes do Nascimento", "en", True, "Wikidata English alias gives full legal name."),
    ("wd-020", "Q12897", "Q12897", "mononym", "Pelé", "贝利", "zh", True, "Wikidata Chinese label for the same entity."),
    ("wd-021", "Q2831", "Q2831", "transliteration_variants", "Michael Jackson", "Майкл Джексон", "ru", True, "Wikidata Russian label for the same entity."),
    ("wd-022", "Q2831", "Q2831", "chinese_romanization", "Michael Jackson", "迈克尔·杰克逊", "zh", True, "Wikidata Chinese label for the same entity."),
    ("wd-023", "Q2831", "Q2831", "western_given_surname", "Michael Jackson", "مايكل جوزيف جاكسون", "ar", True, "Wikidata Arabic alias contains full middle name transliterated."),
    ("wd-024", "Q7186", "Q7186", "hyphenated_multiword_surname", "Marie Sklodowska-Curie", "Marie Curie", "en", True, "Wikidata English alias drops one surname component."),
    ("wd-025", "Q7186", "Q7186", "hyphenated_multiword_surname", "Marie Sklodowska-Curie", "Мария Склодовская-Кюри", "ru", True, "Wikidata Russian label preserves hyphenated surname."),
    ("wd-026", "Q7186", "Q7186", "hyphenated_multiword_surname", "Marie Sklodowska-Curie", "Curie, Maria", "ru", True, "Wikidata Russian alias uses surname-first order."),
    ("wd-027", "Q7245", "Q7245", "mononym", "Mark Twain", "Samuel Langhorne Clemens", "en", True, "Wikidata English alias gives legal name for pen name."),
    ("wd-028", "Q7245", "Q7245", "transliteration_variants", "Mark Twain", "Марк Твен", "ru", True, "Wikidata Russian label for the same entity."),
    ("wd-029", "Q7245", "Q7245", "chinese_romanization", "Mark Twain", "马克·吐温", "zh", True, "Wikidata Chinese label for the same entity."),
    ("wd-030", "Q937", "Q7747", "negative_cross_entity", "Albert Einstein", "Vladimir Putin", "en", False, "Different Wikidata entities."),
    ("wd-031", "Q15031", "Q1058", "negative_cross_entity", "Xi Jinping", "Narendra Modi", "en", False, "Different Wikidata entities."),
    ("wd-032", "Q12897", "Q7245", "negative_cross_entity", "Pelé", "Mark Twain", "en", False, "Different Wikidata entities."),
]


def build_rows() -> list[dict[str, str]]:
    rows = []
    for (
        pair_id,
        qid,
        variant_qid,
        family,
        primary,
        variant,
        language,
        expected,
        note,
    ) in REAL_NAME_PAIRS:
        rows.append(
            {
                "pair_id": pair_id,
                "source": "Wikidata labels/aliases",
                "wikidata_qid": qid,
                "variant_qid": variant_qid,
                "convention_family": family,
                "primary_name": primary,
                "variant_name": variant,
                "variant_language": language,
                "match_expected": str(expected).lower(),
                "structural_note": note,
            }
        )
    return rows


def write_rows(path: Path = OUTPUT_PATH) -> None:
    rows = build_rows()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    write_rows()
    print(f"Wrote {len(build_rows())} Wikidata rows to {OUTPUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
