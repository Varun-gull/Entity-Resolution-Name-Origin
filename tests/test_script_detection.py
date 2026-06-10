import unittest

from src.name_origin.script_detection import detect_script


class ScriptDetectionTest(unittest.TestCase):
    def test_detects_latin_name(self):
        self.assertEqual(detect_script("Gabriel Garcia Marquez").dominant_script, "Latin")

    def test_detects_arabic_name(self):
        self.assertEqual(detect_script("محمد بن سلمان").dominant_script, "Arabic")

    def test_detects_han_name(self):
        self.assertEqual(detect_script("習近平").dominant_script, "Han")

    def test_detects_cyrillic_name(self):
        self.assertEqual(detect_script("Иван Соколов").dominant_script, "Cyrillic")

    def test_flags_mixed_script_name(self):
        result = detect_script("Zhang Wei 张伟")
        self.assertEqual(result.dominant_script, "Latin")
        self.assertTrue(result.has_multiple_scripts)


if __name__ == "__main__":
    unittest.main()
