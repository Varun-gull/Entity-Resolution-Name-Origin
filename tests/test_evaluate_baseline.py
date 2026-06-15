import unittest

from src.name_origin.build_week2_pairs import build_rows
from src.name_origin.build_wikidata_pairs import build_rows as build_wikidata_rows
from src.name_origin.evaluate_baseline import compute_metrics, evaluate_rows


class EvaluateBaselineTest(unittest.TestCase):
    def test_computes_metrics(self):
        rows = [
            {"expected": True, "predicted": True},
            {"expected": True, "predicted": False},
            {"expected": False, "predicted": True},
            {"expected": False, "predicted": False},
        ]
        metrics = compute_metrics(rows)
        self.assertEqual(metrics.tp, 1)
        self.assertEqual(metrics.fn, 1)
        self.assertEqual(metrics.fp, 1)
        self.assertEqual(metrics.tn, 1)
        self.assertEqual(metrics.precision, 0.5)
        self.assertEqual(metrics.recall, 0.5)

    def test_evaluates_name_pair_rows(self):
        rows = [
            {
                "convention_family": "western_given_surname",
                "primary_name": "John Smith",
                "variant_name": "John Smith",
                "match_expected": "true",
                "structural_note": "exact match",
            }
        ]
        evaluated = evaluate_rows(rows)
        self.assertEqual(len(evaluated), 1)
        self.assertTrue(evaluated[0]["expected"])
        self.assertTrue(evaluated[0]["predicted"])

    def test_week2_dataset_builder_creates_first_batch(self):
        rows = build_rows()
        families = {row["convention_family"] for row in rows}
        expected_values = {row["match_expected"] for row in rows}
        self.assertGreaterEqual(len(rows), 200)
        self.assertGreaterEqual(len(families), 8)
        self.assertEqual(expected_values, {"true", "false"})

    def test_wikidata_builder_creates_real_name_sample(self):
        rows = build_wikidata_rows()
        qids = {row["wikidata_qid"] for row in rows}
        languages = {row["variant_language"] for row in rows}
        expected_values = {row["match_expected"] for row in rows}
        self.assertGreaterEqual(len(rows), 25)
        self.assertGreaterEqual(len(qids), 6)
        self.assertIn("zh", languages)
        self.assertIn("ru", languages)
        self.assertIn("hi", languages)
        self.assertEqual(expected_values, {"true", "false"})


if __name__ == "__main__":
    unittest.main()
