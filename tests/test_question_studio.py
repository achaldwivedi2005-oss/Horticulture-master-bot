import unittest
from io import BytesIO

from docx import Document
from docx.shared import RGBColor
from question_studio import parse_question_text, is_duplicate, build_generation_prompt, extract_docx_text


class QuestionStudioTests(unittest.TestCase):
    def test_2020_letter_options_and_tick_answer(self):
        raw = """Q.1
Seed crops of coriander should be harvested when
A. 10% turn yellow
B. 30% turn yellow
C. 50% turn yellow ✓
D. 70% turn yellow
"""
        result = parse_question_text(raw)
        self.assertEqual(result["parsed"], 1)
        self.assertEqual(result["questions"][0]["correct"], 2)
        self.assertEqual(result["questions"][0]["source_number"], 1)

    def test_2026_numeric_options_question_id_and_answer_key(self):
        raw = """Q1. When wheat crop attain crown root initiation stage?
(1) 20-25 Days after sowing
(2) 30-45 Days after sowing
(3) 75-95 Days after sowing
(4) 100-125 Days after sowing
Question ID: 8841   Correct Answer: Option 1
"""
        result = parse_question_text(raw)
        q = result["questions"][0]
        self.assertEqual(q["correct"], 0)
        self.assertEqual(q["source_question_id"], "8841")
        self.assertNotIn("answer_missing", q)

    def test_prime_docx_style_explanation(self):
        raw = """Q1. Botanically, what are the fruit type and primary edible portion of guava?
A) Drupe; mesocarp only
B) Pome; fleshy thalamus only
C) Berry; thalamus and pericarp
D) Balausta; juicy seed coat
Explanation: Guava is an inferior many-seeded berry.
Correct Answer: C
"""
        result = parse_question_text(raw)
        q = result["questions"][0]
        self.assertEqual(q["correct"], 2)
        self.assertIn("inferior many-seeded berry", q["explanation"])

    def test_separate_answer_key_table_is_joined_by_question_number(self):
        raw = """Q.1
Seed crops of coriander should be harvested when
A. 10% turn yellow
B. 30% turn yellow
C. 50% turn yellow
D. 70% turn yellow

Q.2
Pithiness is the physiological disorder of which vegetable?
A. Radish
B. Tomato
C. Cucumber
D. Sweet potato

ANSWER KEY
Correct option for each question (A = Option 1, B = Option 2, C = Option 3, D = Option 4).
Q.No
Ans
Q.No
Ans
1
C
2
A
"""
        result = parse_question_text(raw)
        self.assertEqual(result["parsed"], 2)
        self.assertEqual(result["answer_key_entries"], 2)
        self.assertEqual(result["questions"][0]["correct"], 2)
        self.assertEqual(result["questions"][1]["correct"], 0)
        self.assertEqual(result["missing_answers"], 0)

    def test_matching_list_entries_are_not_mistaken_for_answer_options(self):
        raw = """Q.9
Match List I with List II
List I:
A. Gladiolus
B. Marigold
C. Tuberose
D. Carnation
List II:
I. Caryophyllaceae
II. Asparagaceae
III. Iridaceae
IV. Asteraceae
Choose the correct answer from the options given below:
A. A-II, B-III, C-I, D-IV
B. A-I, B-II, C-IV, D-III
C. A-IV, B-I, C-III, D-II
D. A-III, B-IV, C-II, D-I
Answer: D
"""
        q = parse_question_text(raw)["questions"][0]
        self.assertEqual(len(q["options"]), 4)
        self.assertEqual(q["correct"], 3)
        self.assertIn("Gladiolus", q["question"])
        self.assertIn("Caryophyllaceae", q["question"])

    def test_four_statement_lines_remain_in_question_stem(self):
        raw = """Q2. Consider the following statements:
1. Statement one
2. Statement two
3. Statement three
4. Statement four
Choose the correct answer:
A. 1 and 2 only
B. 2 and 3 only
C. 1, 2 and 4 only
D. All four
Answer: C
"""
        q = parse_question_text(raw)["questions"][0]
        self.assertEqual(len(q["options"]), 4)
        self.assertEqual(q["correct"], 2)
        self.assertIn("Statement four", q["question"])

    def test_missing_answer_never_defaults_to_option_a(self):
        raw = """Q2. Which crop?
A) Apple
B) Mango
C) Guava
D) Banana
"""
        q = parse_question_text(raw)["questions"][0]
        self.assertTrue(q["answer_missing"])
        self.assertNotIn("correct", q)

    def test_duplicate_detection(self):
        a = {"question": "Which crop is called king of fruits?", "options": ["Apple", "Mango", "Guava", "Banana"]}
        b = {"question": "Which crop is known as the king of fruits?", "options": ["Apple", "Mango", "Guava", "Banana"]}
        self.assertTrue(is_duplicate(b, [a], threshold=0.80)[0])

    def test_prime_docx_green_option_and_source_id_are_recognized(self):
        document = Document()
        document.add_paragraph("Q1. Which fruit is a berry?")
        for text in ("A) Apple", "B) Guava", "C) Mango", "D) Banana"):
            paragraph = document.add_paragraph()
            run = paragraph.add_run(text)
            if text.startswith("B)"):
                run.font.color.rgb = RGBColor(0, 128, 0)
        document.add_paragraph("Question ID: HM-G-21")
        document.add_paragraph("Explanation: Guava is a many-seeded berry.")
        buffer = BytesIO()
        document.save(buffer)

        extracted = extract_docx_text(buffer.getvalue())
        question = parse_question_text(extracted)["questions"][0]
        self.assertEqual(question["correct"], 1)
        self.assertEqual(question["source_question_id"], "HM-G-21")
        self.assertIn("many-seeded berry", question["explanation"])

    def test_merged_docx_table_cells_are_extracted_once(self):
        document = Document()
        table = document.add_table(rows=1, cols=2)
        table.cell(0, 0).merge(table.cell(0, 1)).text = "Merged Guava question"
        buffer = BytesIO()
        document.save(buffer)

        extracted = extract_docx_text(buffer.getvalue())
        self.assertEqual(extracted.count("Merged Guava question"), 1)

    def test_book_prompt_is_source_restricted(self):
        prompt = build_generation_prompt("Guava", 10, "Hard", ["matching"], source_text="Book text")
        self.assertIn("ONLY the supplied source text", prompt)
        self.assertIn("Book text", prompt)


if __name__ == "__main__":
    unittest.main()
