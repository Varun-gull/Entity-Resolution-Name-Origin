"""Public name-frequency priors for token-role decisions.

The data is used only to judge how strong a shared token is as match evidence.
It does not infer race, ethnicity, nationality, birthplace, or identity.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "public_name_frequencies.csv"


@dataclass(frozen=True)
class NameFrequencyPrior:
    """Public frequency/rank evidence for one name token."""

    name: str
    role: str
    rank: int | None
    count: int | None
    source: str


def _parse_int(value: str | None) -> int | None:
    if value is None or value == "":
        return None
    return int(value)


@lru_cache(maxsize=1)
def load_name_frequency_priors(path: Path = DATA_PATH) -> dict[tuple[str, str], NameFrequencyPrior]:
    """Load checked-in public priors keyed by `(role, normalized_name)`."""
    priors: dict[tuple[str, str], NameFrequencyPrior] = {}
    if not path.exists():
        return priors

    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            name = (row.get("name") or "").strip().lower()
            role = (row.get("role") or "").strip().lower()
            source = (row.get("source") or "").strip()
            if not name or role not in {"given", "surname"}:
                continue
            priors[(role, name)] = NameFrequencyPrior(
                name=name,
                role=role,
                rank=_parse_int(row.get("rank")),
                count=_parse_int(row.get("count")),
                source=source,
            )

    return priors


def lookup_name_prior(name: str, role: str) -> NameFrequencyPrior | None:
    """Return public frequency evidence for a token/role pair."""
    return load_name_frequency_priors().get((role, name.strip().lower()))


def is_common_given_name(name: str) -> bool:
    """Return whether the token appears in the public given-name prior set."""
    return lookup_name_prior(name, "given") is not None


def is_common_surname(name: str) -> bool:
    """Return whether the token appears in the public surname prior set."""
    return lookup_name_prior(name, "surname") is not None


def describe_prior(name: str, role: str) -> str | None:
    """Return a short explanation phrase for public prior evidence."""
    prior = lookup_name_prior(name, role)
    if not prior:
        return None

    label = name.strip().title()
    if prior.role == "surname" and prior.rank and prior.count:
        return f"{label} is public surname-frequency rank #{prior.rank} ({prior.count:,} occurrences)"
    if prior.role == "given" and prior.rank:
        return f"{label} appears in the public given-name frequency table at rank #{prior.rank}"
    return f"{label} appears in the public {prior.role}-name prior table"
