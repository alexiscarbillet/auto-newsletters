"""Daily uncommon words email: one English, one French and one Spanish word."""

import datetime
import os
import re

from .base import BaseGenerator


class WordsGenerator(BaseGenerator):
    """Teach one uncommon word per language, explained in English."""

    LANGUAGES = ("English", "French", "Spanish")

    def __init__(self):
        super().__init__(topic="words")
        self.report_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "words.md")

    def create_prompt(self, history: str) -> str:
        return f"""
You are a lexicographer writing a short daily email that teaches uncommon words to a curious reader who speaks English, French and Spanish.

WORDS ALREADY SENT (never use them again, nor another form of them):
{history}

YOUR TASK:
- Choose three words: one English, one French and one Spanish.
- Choose each word on its own merits. They do not need to be translations of each other or share a theme.
- Each word must be real, found in a major dictionary (Oxford or Merriam-Webster, Le Robert or Larousse, the RAE dictionary).
- Pick words that most educated native speakers would not use often, but that are still usable in writing or conversation today. Avoid very technical, obsolete or offensive words.
- Vary the parts of speech and subjects from day to day.
- Write every explanation in English. Only the word itself and its example sentence are in the original language.
- If the origin is uncertain, say so. Do not invent one.

OUTPUT FORMAT:
Start with these three lines, with only the word after the colon (dictionary form, no article):
ENGLISH_WORD: [word]
FRENCH_WORD: [word]
SPANISH_WORD: [word]

Then this Markdown, with one section per language in the order English, French, Spanish, and nothing after it:

## English: [word]

*[part of speech, with gender for French and Spanish nouns]* · [IPA pronunciation]

- **Meaning:** [clear definition in English, 1-2 sentences]
- **Example:** [natural sentence in the word's language]
- **Translation:** [English translation of the example; leave this line out for the English word]
- **Origin:** [one sentence]
- **When to use it:** [register, nuance or closest common synonym, one sentence]
"""

    def extract_words(self, response_text: str) -> dict[str, str]:
        """Return the word chosen for each language; fail if one is missing."""
        words = {}
        for language in self.LANGUAGES:
            match = re.search(rf"^\W*{language}_WORD\W*:(.*)$", response_text, re.I | re.M)
            word = match.group(1).strip(" \t\r*_`[]\"") if match else ""
            if not word:
                raise ValueError(f"No {language} word in the response")
            words[language] = word
        return words

    def extract_tracking_id(self, response_text: str) -> str:
        words = self.extract_words(response_text)
        return " | ".join(f"{language}: {word}" for language, word in words.items())

    def check_not_sent(self, words: dict[str, str]):
        """Fail on a repeated word, so that the workflow tries again."""
        history = self.get_history().casefold()
        for language, word in words.items():
            sent = re.escape(f"{language}: {word}".casefold()) + r"(?= \||$)"
            if re.search(sent, history, re.M):
                raise ValueError(f"{language} word already sent: {word}")

    def process_response(self, response_text: str):
        # Check everything before saving: a failed attempt must not leave words in the history.
        words = self.extract_words(response_text)
        self.check_not_sent(words)
        start = re.search(r"^## ", response_text, re.M)
        if not start:
            raise ValueError("No word sections in the response")
        body = response_text[start.start():].strip().removesuffix("```").strip()

        today = datetime.date.today()
        with open(self.report_path, "w", encoding="utf-8") as report:
            report.write(f"# Uncommon Words - {today}\n\n{body}\n")
        self.save_entry(f"- {today} | {self.extract_tracking_id(response_text)}")


def generate_words():
    """Generate the daily uncommon words email."""
    WordsGenerator().generate()


if __name__ == "__main__":
    generate_words()
