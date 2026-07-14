import csv
import re
import unittest
from collections import Counter
from pathlib import Path

from src.name_origin.build_holdout_pairs import ROWS_PER_FAMILY, build_rows
from src.name_origin.evaluate_holdout import build_report


HOLDOUT_PATH = Path("data/holdout_name_pairs.csv")
REFERENCE_PATH = Path("data/week6_name_pairs.csv")
OLD_DATASET_PATHS = [
    Path("data/week2_name_pairs.csv"),
    Path("data/week6_name_pairs.csv"),
    Path("data/sample_names.csv"),
    Path("data/cross_script_name_pairs.csv"),
    Path("data/wikidata_name_pairs.csv"),
]


def _normalize(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def _pair_key(row: dict[str, str]) -> tuple[str, str, str]:
    return (
        row["convention_family"],
        _normalize(row["primary_name"]),
        _normalize(row["variant_name"]),
    )


def _unordered_pair_key(row: dict[str, str]) -> tuple[str, tuple[str, str]]:
    return (
        row["convention_family"],
        tuple(sorted([_normalize(row["primary_name"]), _normalize(row["variant_name"])])),
    )


class HoldoutDatasetTest(unittest.TestCase):
    def test_holdout_schema_matches_main_dataset(self):
        with REFERENCE_PATH.open(newline="", encoding="utf-8") as reference_file:
            reference_fields = csv.DictReader(reference_file).fieldnames
        with HOLDOUT_PATH.open(newline="", encoding="utf-8") as holdout_file:
            holdout_reader = csv.DictReader(holdout_file)
            holdout_fields = holdout_reader.fieldnames
            rows = list(holdout_reader)

        self.assertEqual(holdout_fields, reference_fields)
        self.assertEqual(len(rows), 1200)

    def test_holdout_balances_convention_families(self):
        with HOLDOUT_PATH.open(newline="", encoding="utf-8") as holdout_file:
            rows = list(csv.DictReader(holdout_file))

        counts = Counter(row["convention_family"] for row in rows)
        labels = Counter(row["match_expected"] for row in rows)

        self.assertEqual(len(counts), 12)
        self.assertTrue(all(count == ROWS_PER_FAMILY for count in counts.values()))
        self.assertEqual(labels["true"], 600)
        self.assertEqual(labels["false"], 600)

    def test_holdout_builder_matches_committed_file(self):
        with HOLDOUT_PATH.open(newline="", encoding="utf-8") as holdout_file:
            committed_rows = list(csv.DictReader(holdout_file))

        self.assertEqual(committed_rows, build_rows())

    def test_holdout_has_unique_pairs(self):
        with HOLDOUT_PATH.open(newline="", encoding="utf-8") as holdout_file:
            rows = list(csv.DictReader(holdout_file))

        ordered_keys = {_pair_key(row) for row in rows}
        unordered_keys = {_unordered_pair_key(row) for row in rows}

        self.assertEqual(len(ordered_keys), len(rows))
        self.assertEqual(len(unordered_keys), len(rows))

    def test_holdout_pairs_do_not_overlap_old_datasets(self):
        with HOLDOUT_PATH.open(newline="", encoding="utf-8") as holdout_file:
            holdout_rows = list(csv.DictReader(holdout_file))

        old_keys = set()
        for path in OLD_DATASET_PATHS:
            with path.open(newline="", encoding="utf-8") as old_file:
                for row in csv.DictReader(old_file):
                    old_keys.add(_pair_key(row))
                    old_keys.add(_unordered_pair_key(row))

        overlap = [
            row
            for row in holdout_rows
            if _pair_key(row) in old_keys or _unordered_pair_key(row) in old_keys
        ]
        self.assertEqual(overlap, [])

    def test_holdout_report_includes_misses_section(self):
        report = build_report()

        self.assertIn("Independent Holdout Dataset", report)
        self.assertIn("Current Misses To Investigate", report)
        self.assertIn("Convention-aware accuracy", report)


if __name__ == "__main__":
    unittest.main()
