import os
import tempfile
import unittest
from unittest.mock import patch

from generators.words import WordsGenerator

RESPONSE = """ENGLISH_WORD: petrichor
**FRENCH_WORD:** dépaysement
SPANISH_WORD: madrugada

## English: petrichor

- **Meaning:** The smell of rain on dry earth.

## French: dépaysement

- **Meaning:** The feeling of being away from home.

## Spanish: madrugada

- **Meaning:** The hours between midnight and dawn.
"""


class WordsGeneratorTest(unittest.TestCase):
    @patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}, clear=False)
    @patch("generators.base.genai.Client")
    def setUp(self, _mock_client):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.generator = WordsGenerator()
        self.generator.report_path = os.path.join(folder.name, "words.md")

    def process(self, response, history=""):
        with patch.object(self.generator, "get_history", return_value=history), \
             patch.object(self.generator, "save_entry") as save:
            try:
                self.generator.process_response(response)
            finally:
                self.saved = [call.args[0] for call in save.call_args_list]

    def test_prompt_includes_history(self):
        self.assertIn("English: limerence", self.generator.create_prompt("- English: limerence"))

    def test_saves_report_and_history(self):
        self.process(RESPONSE)
        self.assertEqual(len(self.saved), 1)
        self.assertTrue(
            self.saved[0].endswith("| English: petrichor | French: dépaysement | Spanish: madrugada")
        )
        with open(self.generator.report_path, encoding="utf-8") as f:
            report = f.read()
        self.assertTrue(report.startswith("# Uncommon Words - "))
        self.assertIn("## French: dépaysement", report)
        self.assertNotIn("_WORD", report)

    def test_rejects_missing_or_repeated_words_without_saving(self):
        with self.assertRaises(ValueError):
            self.process(RESPONSE.replace("SPANISH_WORD: madrugada\n", "SPANISH_WORD:\n"))
        self.assertEqual(self.saved, [])
        for history in ("- 2026-12-01 | English: x | French: Dépaysement | Spanish: y",
                        "- 2026-12-01 | English: x | French: y | Spanish: madrugada"):
            with self.assertRaises(ValueError):
                self.process(RESPONSE, history)
            self.assertEqual(self.saved, [])

    def test_accepts_word_that_only_starts_a_sent_one(self):
        self.process(RESPONSE, "- 2026-12-01 | English: petrichors | French: x | Spanish: madrugadas")
        self.assertEqual(len(self.saved), 1)


if __name__ == "__main__":
    unittest.main()
