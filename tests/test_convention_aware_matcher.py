import unittest
from pathlib import Path

from src.name_origin.evaluate_baseline import read_name_pairs
from src.name_origin.evaluate_convention_aware import evaluate_rows
from src.name_origin.convention_aware_matcher import (
    explain_score_stages,
    score_pair_convention_aware,
)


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

    def test_public_nickname_data_improves_match(self):
        result = score_pair_convention_aware("Margaret Hill", "Peggy Hill")
        self.assertTrue(result.decision)
        self.assertEqual(result.rule, "nickname_normalization")
        self.assertGreater(result.score, result.baseline_score)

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
        self.assertEqual(result.score, result.baseline_score)
        self.assertIn("public surname-frequency rank #1", result.explanation)

    def test_shared_given_name_false_positive_guard(self):
        result = score_pair_convention_aware("Olivia Smith", "Olivia Johnson")
        self.assertFalse(result.decision)
        self.assertEqual(result.rule, "token_role_guard")
        self.assertEqual(result.score, result.baseline_score)
        self.assertIn("public given-name frequency table", result.explanation)

    def test_particle_false_positive_guard(self):
        result = score_pair_convention_aware("Carlos de la Cruz", "Carlos de Leon")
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

    def test_patronymic_variant_does_not_become_new_false_negative(self):
        # Both records spell out a marker, so the operative fact is that ibn and bin mean
        # the same thing, not that either one should be deleted.
        result = score_pair_convention_aware("Hassan ibn Ali", "Hasan bin Ali")
        self.assertTrue(result.decision)
        self.assertEqual(result.rule, "patronymic_marker_alias")

    def test_abbreviated_patronymic_marker_reads_as_the_full_marker(self):
        result = score_pair_convention_aware("Omar ibn al Khattab", "Umar b. Khattab")
        self.assertTrue(result.decision)
        stages = {
            stage.key: stage
            for stage in explain_score_stages("Omar ibn al Khattab", "Umar b. Khattab")
        }
        alias = stages["patronymic_marker_alias"]
        # "b." is rewritten to the marker rather than either token being dropped.
        self.assertIn(("b -> ibn", "swap"), alias.tokens_b)
        self.assertNotIn("drop", [mark for _token, mark in alias.tokens_a])
        self.assertGreater(alias.candidate, result.baseline_score)

    def test_plain_middle_initial_is_not_read_as_a_patronymic_marker(self):
        # Without a spelled-out marker on the other side, "B." is an ordinary middle initial.
        stages = {
            stage.key: stage for stage in explain_score_stages("John B. Smith", "John Smith")
        }
        self.assertIsNone(stages["patronymic_marker_alias"].candidate)

    def test_romanization_variant_does_not_become_new_false_negative(self):
        result = score_pair_convention_aware("Chou Yun Fat", "Chow Yun Fat")
        self.assertTrue(result.decision)
        self.assertEqual(result.rule, "romanization_variant")

    def test_patronymic_marker_can_confirm_high_baseline_match(self):
        result = score_pair_convention_aware("Mohammed bin Salman", "Mohammed Salman")
        self.assertTrue(result.decision)
        self.assertEqual(result.rule, "patronymic_marker_folding")
        self.assertEqual(result.score, result.baseline_score)
        self.assertIn("Confirmed match evidence", result.explanation)

    def test_family_name_order_handles_three_token_rotation(self):
        result = score_pair_convention_aware("Kim Min Jun", "Min Jun Kim")
        self.assertTrue(result.decision)
        self.assertEqual(result.rule, "family_name_order")

    def test_slavic_patronymic_middle_name_can_be_optional(self):
        result = score_pair_convention_aware("Ivan Petrovich Sokolov", "Ivan Sokolov")
        self.assertTrue(result.decision)
        self.assertEqual(result.rule, "optional_patronymic_middle")
        self.assertIn("patronymic", result.explanation)

    def test_compound_surname_can_confirm_partial_form(self):
        result = score_pair_convention_aware("Maria Garcia Lopez", "Maria Garcia")
        self.assertTrue(result.decision)
        self.assertEqual(result.rule, "compound_surname_overlap")

    def test_benchmark_adds_no_new_errors_against_baseline(self):
        rows = read_name_pairs(Path("data/week2_name_pairs.csv"))
        evaluated = evaluate_rows(rows)
        added_false_negatives = [
            row
            for row in evaluated
            if row["expected"] is True and row["baseline_predicted"] is True and row["predicted"] is False
        ]
        added_false_positives = [
            row
            for row in evaluated
            if row["expected"] is False and row["baseline_predicted"] is False and row["predicted"] is True
        ]
        recovered_positives = [
            row
            for row in evaluated
            if row["expected"] is True and row["baseline_predicted"] is False and row["predicted"] is True
        ]
        corrected_false_matches = [
            row
            for row in evaluated
            if row["expected"] is False and row["baseline_predicted"] is True and row["predicted"] is False
        ]

        self.assertEqual(added_false_negatives, [])
        self.assertEqual(added_false_positives, [])
        self.assertGreater(len(recovered_positives), 0)
        self.assertGreater(len(corrected_false_matches), 0)


if __name__ == "__main__":
    unittest.main()
