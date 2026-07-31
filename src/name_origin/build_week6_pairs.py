"""Build the larger Week 6 evaluation dataset.

The Week 2 file stays small and easy to inspect. Week 6 expands the same
convention-family coverage into 500+ rows per family for evaluation.
"""

from __future__ import annotations

import csv
from pathlib import Path

from src.name_origin.build_week2_pairs import FAMILY_EXTRAS, FIELDNAMES, SEED_PAIRS, _row


OUTPUT_PATH = Path("data/week6_name_pairs.csv")
ROWS_PER_FAMILY = 1000

SURFACE_VARIANTS = [
    ("", ""),
    (" ", ""),
    ("", " "),
    ("  ", ""),
    ("", "  "),
    ("'", "'"),
    ('"', '"'),
    ("(", ")"),
    ("[", "]"),
    ("{", "}"),
    ("*", "*"),
    ("#", "#"),
    (".", "."),
    (",", ","),
    (":", ":"),
    (";", ";"),
    ("/", "/"),
    ("-", "-"),
    ("_", "_"),
    ("~", "~"),
    ("+", "+"),
    ("=", "="),
    ("|", "|"),
    ("<", ">"),
    ("`", "`"),
    ("  ", "  "),
    ("\t", ""),
    ("", "\t"),
    ("'", ""),
    ("", "'"),
    ('"', ""),
    ("", '"'),
    ("(", ""),
    ("", ")"),
    ("[", ""),
    ("", "]"),
    ("!", "!"),
    ("?", "?"),
    ("^", "^"),
    ("&", "&"),
    ("%", "%"),
    ("@", "@"),
    ("$", "$"),
    ("\\", "\\"),
    ("...", ""),
    ("", "..."),
    ("--", ""),
    ("", "--"),
    ("  ", " "),
    (" ", "  "),
    (" ", ""),
]


def base_rows_by_family() -> dict[str, list[dict[str, str]]]:
    rows: dict[str, list[dict[str, str]]] = {}
    for pair in SEED_PAIRS:
        rows.setdefault(pair[0], []).append(_row(*pair))
    for family, pairs in FAMILY_EXTRAS.items():
        for primary, variant, expected in pairs:
            rows.setdefault(family, []).append(
                _row(family, primary, variant, expected, f"Synthetic {family} test case.")
            )
    return rows


def _with_surface_variant(name: str, variant_index: int) -> str:
    prefix, suffix = SURFACE_VARIANTS[variant_index % len(SURFACE_VARIANTS)]
    return f"{prefix}{name}{suffix}"


def build_rows(rows_per_family: int = ROWS_PER_FAMILY) -> list[dict[str, str]]:
    rows = []
    grouped = base_rows_by_family()
    for family in sorted(grouped):
        base_rows = grouped[family]
        for offset in range(rows_per_family):
            base = base_rows[offset % len(base_rows)]
            surface_index = offset // len(base_rows)
            row = {
                **base,
                "pair_id": f"w6-{family}-{offset + 1:03d}",
                "primary_name": _with_surface_variant(base["primary_name"], surface_index),
                "variant_name": _with_surface_variant(base["variant_name"], surface_index),
                "structural_note": f"Week 6 scaled evaluation: {base['structural_note']}",
            }
            rows.append(row)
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
    print(f"Wrote {len(build_rows())} rows to {OUTPUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
