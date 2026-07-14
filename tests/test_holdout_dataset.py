import csv
import unittest
from collections import Counter
from pathlib import Path

from src.name_origin.evaluate_holdout import build_report


HOLDOUT_PATH = Path("data/holdout_name_pairs.csv")
REFERENCE_PATH = Path("data/week6_name_pairs.csv")


class HoldoutDatasetTest(unittest.TestCase):
    def test_holdout_schema_matches_main_dataset(self):
        with REFERENCE_PATH.open(newline="", encoding="utf-8") as reference_file:
            reference_fields = csv.DictReader(reference_file).fieldnames
        with HOLDOUT_PATH.open(newline="", encoding="utf-8") as holdout_file:
            holdout_reader = csv.DictReader(holdout_file)
            holdout_fields = holdout_reader.fieldnames
            rows = list(holdout_reader)

        self.assertEqual(holdout_fields, reference_fields)
        self.assertEqual(len(rows), 96)

    def test_holdout_balances_convention_families(self):
        with HOLDOUT_PATH.open(newline="", encoding="utf-8") as holdout_file:
            rows = list(csv.DictReader(holdout_file))

        counts = Counter(row["convention_family"] for row in rows)
        labels = Counter(row["match_expected"] for row in rows)

        self.assertEqual(len(counts), 12)
        self.assertTrue(all(count == 8 for count in counts.values()))
        self.assertEqual(labels["true"], 48)
        self.assertEqual(labels["false"], 48)

    def test_holdout_report_includes_misses_section(self):
        report = build_report()

        self.assertIn("Independent Holdout Dataset", report)
        self.assertIn("Current Misses To Investigate", report)
        self.assertIn("Convention-aware accuracy", report)


if __name__ == "__main__":
    unittest.main()
