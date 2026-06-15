import unittest

from src.name_origin.baseline_matcher import normalize_name, score_pair


class BaselineMatcherTest(unittest.TestCase):
    def test_normalizes_case_accents_and_punctuation(self):
        self.assertEqual(normalize_name("  María   López-García "), "maria lopez garcia")

    def test_scores_exact_match(self):
        result = score_pair("Sukarno", "Sukarno")
        self.assertTrue(result.decision)
        self.assertEqual(result.score, 1.0)

    def test_scores_order_reversal_as_match_in_origin_blind_baseline(self):
        result = score_pair("Xi Jinping", "Jinping Xi")
        self.assertTrue(result.decision)
        self.assertGreaterEqual(result.token_sort_score, result.threshold)

    def test_rejects_clear_non_match(self):
        result = score_pair("John Smith", "Jane Williams")
        self.assertFalse(result.decision)

    def test_records_component_scores(self):
        result = score_pair("Mohammed bin Salman", "Mohamed b. Salman")
        self.assertGreater(result.score, 0)
        self.assertGreater(result.jaro_winkler_score, 0)
        self.assertGreater(result.metaphone_score, 0)


if __name__ == "__main__":
    unittest.main()
