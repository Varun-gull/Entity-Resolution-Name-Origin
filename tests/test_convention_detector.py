import unittest

from src.name_origin.convention_detector import detect_convention


class ConventionDetectorTest(unittest.TestCase):
    def test_detects_particles(self):
        result = detect_convention("Anna van der Berg")
        self.assertTrue(result.has_particle)
        self.assertIn("particle", result.detected_families)

    def test_detects_patronymic_marker(self):
        result = detect_convention("Mohammed bin Salman")
        self.assertTrue(result.has_patronymic_marker)
        self.assertIn("patronymic_marker", result.detected_families)

    def test_detects_patronymic_marker_abbreviation(self):
        result = detect_convention("Aisha b. Khalid")
        self.assertTrue(result.has_patronymic_marker)
        self.assertIn("patronymic_marker", result.detected_families)
        self.assertNotIn("initial_based", result.detected_families)

    def test_detects_initials(self):
        result = detect_convention("R. Madhavan")
        self.assertTrue(result.has_initials)
        self.assertIn("initial_based", result.detected_families)

    def test_detects_hyphenated_token(self):
        result = detect_convention("Maria Lopez-Garcia")
        self.assertTrue(result.has_hyphenated_token)
        self.assertIn("hyphenated_or_compound_surname", result.detected_families)

    def test_detects_comma_order(self):
        result = detect_convention("Einstein, Albert")
        self.assertTrue(result.has_comma_order)
        self.assertIn("surname_first_comma_order", result.detected_families)

    def test_detects_mononym(self):
        result = detect_convention("Pele")
        self.assertTrue(result.is_mononym)
        self.assertIn("mononym", result.detected_families)

    def test_detects_possible_family_name_first(self):
        result = detect_convention("Xi Jinping")
        self.assertTrue(result.possible_family_name_first)
        self.assertIn("possible_family_name_first", result.detected_families)

    def test_detects_non_latin_transliteration_need(self):
        result = detect_convention("محمد بن سلمان")
        self.assertEqual(result.dominant_script, "Arabic")
        self.assertTrue(result.needs_transliteration)
        self.assertIn("script_or_transliteration", result.detected_families)

    def test_falls_back_to_western_candidate(self):
        result = detect_convention("John Smith")
        self.assertEqual(result.detected_families, ["western_given_surname_candidate"])

    def test_does_not_claim_nationality_or_culture(self):
        result = detect_convention("Xi Jinping")
        explanation = result.explanation.lower()
        self.assertNotIn("nationality", explanation)
        self.assertNotIn("culture", explanation)
        self.assertNotIn("ethnicity", explanation)


if __name__ == "__main__":
    unittest.main()
