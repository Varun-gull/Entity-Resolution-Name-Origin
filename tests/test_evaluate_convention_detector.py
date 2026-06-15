import unittest

from src.name_origin.evaluate_convention_detector import (
    evaluate_rows,
    family_metrics,
    overall_accuracy,
)


class EvaluateConventionDetectorTest(unittest.TestCase):
    def test_evaluates_expected_family_subset(self):
        rows = [
            {
                "name": "Mohammed bin Salman",
                "expected_families": "patronymic_marker|particle",
                "note": "multiple labels",
            }
        ]
        evaluated = evaluate_rows(rows)
        self.assertTrue(evaluated[0]["correct"])
        self.assertIn("patronymic_marker", evaluated[0]["detected"])
        self.assertIn("particle", evaluated[0]["detected"])

    def test_overall_accuracy(self):
        evaluated = [
            {"correct": True},
            {"correct": False},
            {"correct": True},
        ]
        self.assertEqual(overall_accuracy(evaluated), 2 / 3)

    def test_family_metrics(self):
        evaluated = [
            {
                "expected": {"particle"},
                "detected": {"particle"},
                "correct": True,
            },
            {
                "expected": {"mononym"},
                "detected": {"western_given_surname_candidate"},
                "correct": False,
            },
        ]
        metrics = family_metrics(evaluated)
        self.assertEqual(metrics["particle"].accuracy, 1.0)
        self.assertEqual(metrics["mononym"].accuracy, 0.0)


if __name__ == "__main__":
    unittest.main()
