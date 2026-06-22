import unittest
from collections import Counter

from src.name_origin.build_week6_pairs import ROWS_PER_FAMILY, build_rows
from src.name_origin.evaluate_week6 import build_report


class Week6EvaluationTest(unittest.TestCase):
    def test_week6_dataset_has_500_rows_per_family(self):
        rows = build_rows()
        counts = Counter(row["convention_family"] for row in rows)

        self.assertEqual(len(counts), 12)
        self.assertTrue(all(count == ROWS_PER_FAMILY for count in counts.values()))

    def test_week6_report_separates_synthetic_and_real_slices(self):
        report = build_report()

        self.assertIn("Scaled Synthetic Benchmark", report)
        self.assertIn("Human-Checkable Real/Wikidata Slice", report)
        self.assertIn("Error Uniformity", report)
        self.assertIn("Per-Family Lift", report)


if __name__ == "__main__":
    unittest.main()
