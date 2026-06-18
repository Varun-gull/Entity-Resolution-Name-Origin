import unittest

from src.name_origin.transliteration_aliases import transliterated_forms, transliteration_score


class TransliterationAliasesTest(unittest.TestCase):
    def test_expands_cyrillic_label(self):
        forms = transliterated_forms("Майкл Джексон")
        self.assertIn("michael jackson", forms)

    def test_expands_chinese_label(self):
        forms = transliterated_forms("马克·吐温")
        self.assertIn("mark twain", forms)

    def test_scores_cross_script_pair(self):
        result = transliteration_score("Michael Jackson", "Майкл Джексон")
        self.assertEqual(result.score, 1.0)

    def test_generic_cyrillic_romanization(self):
        forms = transliterated_forms("Лев Толстой")
        self.assertIn("lev tolstoy", forms)

    def test_common_arabic_token_aliases(self):
        result = transliteration_score("Muhammad Ali", "محمد علي")
        self.assertEqual(result.score, 1.0)

    def test_han_unidecode_form(self):
        forms = transliterated_forms("张伟")
        self.assertIn("zhang wei", forms)


if __name__ == "__main__":
    unittest.main()
