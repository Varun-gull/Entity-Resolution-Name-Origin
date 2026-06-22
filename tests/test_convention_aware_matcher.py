import unittest

from src.name_origin.convention_aware_matcher import score_pair_convention_aware


class ConventionAwareMatcherTest(unittest.TestCase):
    def test_initial_expansion_improves_match(self):
        result = score_pair_convention_aware("R. Madhavan", "Ranganathan Madhavan")
        self.assertTrue(result.decision)
        self.assertEqual(result.rule, "initial_expansion")
        self.assertGreater(result.score, result.baseline_score)

    def test_surname_initial_expansion_match(self):
        result = score_pair_convention_aware("Varun Gullanki", "Varun G.")
        self.assertTrue(result.decision)
        self.assertEqual(result.rule, "initial_expansion")

    def test_nickname_normalization_improves_match(self):
        result = score_pair_convention_aware("Robert Smith", "Bob Smith")
        self.assertTrue(result.decision)
        self.assertEqual(result.rule, "nickname_normalization")

    def test_family_name_order_match(self):
        result = score_pair_convention_aware("Xi Jinping", "Jinping Xi")
        self.assertTrue(result.decision)

    def test_particle_folding_match(self):
        result = score_pair_convention_aware("Anna van der Berg", "Anna Vanderberg")
        self.assertTrue(result.decision)

    def test_shared_surname_false_positive_guard(self):
        result = score_pair_convention_aware("John Smith", "Jane Smith")
        self.assertFalse(result.decision)
        self.assertEqual(result.rule, "token_role_guard")

    def test_shared_given_name_false_positive_guard(self):
        result = score_pair_convention_aware("Michael Brown", "Michael Green")
        self.assertFalse(result.decision)
        self.assertEqual(result.rule, "token_role_guard")

    def test_explanation_does_not_claim_nationality_or_culture(self):
        result = score_pair_convention_aware("Xi Jinping", "Jinping Xi")
        explanation = result.explanation.lower()
        self.assertNotIn("nationality", explanation)
        self.assertNotIn("culture", explanation)
        self.assertNotIn("ethnicity", explanation)

    def test_transliteration_alias_improves_cross_script_match(self):
        result = score_pair_convention_aware("Michael Jackson", "Майкл Джексон")
        self.assertTrue(result.decision)
        self.assertEqual(result.rule, "transliteration_alias")
        self.assertGreater(result.score, result.baseline_score)


if __name__ == "__main__":
    unittest.main()
