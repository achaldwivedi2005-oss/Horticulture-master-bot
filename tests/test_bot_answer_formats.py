"""Regression tests for the answer-key regex used by bot.py.

These tests extract the production regexes from the AST so importing bot.py
(and initializing Telegram/database services) is not required.
"""
import ast
import re
import unittest
from pathlib import Path


BOT_SOURCE = Path(__file__).resolve().parents[1] / "bot.py"


def production_patterns():
    tree = ast.parse(BOT_SOURCE.read_text(encoding="utf-8"))
    answer_pattern = None
    strip_pattern = None

    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "ANS_REGEX"
            for target in node.targets
        ):
            answer_pattern = ast.literal_eval(node.value.args[0])

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "parse_question":
            for child in ast.walk(node):
                if not isinstance(child, ast.Call):
                    continue
                if (isinstance(child.func, ast.Attribute)
                        and isinstance(child.func.value, ast.Name)
                        and child.func.value.id == "re"
                        and child.func.attr == "sub"
                        and len(child.args) >= 2
                        and isinstance(child.args[0], ast.Constant)
                        and isinstance(child.args[0].value, str)
                        and "correct\\s*answer" in child.args[0].value):
                    strip_pattern = child.args[0].value
                    break
            break

    if not answer_pattern or not strip_pattern:
        raise AssertionError("Could not locate production answer patterns in bot.py")
    return re.compile(answer_pattern), re.compile(strip_pattern)


class TelegramAnswerFormatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.answer_regex, cls.strip_regex = production_patterns()

    def assert_answer(self, text, expected):
        match = self.answer_regex.search(text)
        self.assertIsNotNone(match, text)
        self.assertEqual(match.group(1).upper(), expected)

    def test_supported_answer_key_formats(self):
        for text in ("Ans. B", "Answer: B", "Correct Answer is B",
                     "Correct Answer: Option B", "Answer = (B)"):
            with self.subTest(text=text):
                self.assert_answer(text, "B")

    def test_numeric_answer_key_formats(self):
        self.assert_answer("Ans. 2", "2")
        self.assert_answer("Correct Answer is Option 4", "4")

    def test_answer_marker_is_removed_from_question_text(self):
        for text in ("Ans. B", "Answer: B", "Correct Answer is B"):
            with self.subTest(text=text):
                self.assertEqual(self.strip_regex.sub("", text).strip(), "")

    def test_answer_parser_does_not_match_option_text_as_answer(self):
        for text in ("Answer: Banana", "Correct Answer is botanical",
                     "The answer is Bacterial wilt"):
            with self.subTest(text=text):
                self.assertIsNone(self.answer_regex.search(text))


if __name__ == "__main__":
    unittest.main()
