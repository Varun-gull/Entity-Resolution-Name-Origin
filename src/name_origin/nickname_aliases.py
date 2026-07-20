"""Nickname aliases loaded from public data.

The source file is a focused Apache-2.0 subset from carltonnorthern/nicknames.
Nicknames are used only as name-string aliases, never as demographic signals.
"""

from __future__ import annotations

import csv
from functools import lru_cache
from pathlib import Path


DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "public_nicknames.csv"


@lru_cache(maxsize=1)
def load_nickname_aliases(path: Path = DATA_PATH) -> dict[str, str]:
    """Return nickname/variant token to canonical given-name token."""
    aliases: dict[str, str] = {}
    if not path.exists():
        return aliases

    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            canonical = (row.get("name1") or "").strip().lower()
            nickname = (row.get("name2") or "").strip().lower()
            relationship = (row.get("relationship") or "").strip().lower()
            if not canonical or not nickname or relationship != "has_nickname":
                continue
            aliases.setdefault(canonical, canonical)
            aliases[nickname] = canonical

    return aliases


def canonical_nickname(token: str) -> str:
    """Map a token to its canonical given-name form when a nickname is known."""
    normalized = token.strip().lower()
    return load_nickname_aliases().get(normalized, normalized)
