import unittest
import json
from io import BytesIO

from docx import Document
from docx.shared import RGBColor
from question_studio import (
    parse_question_text, is_duplicate, build_generation_prompt, extract_docx_text,
    BulkQuestionEditError, prepare_bulk_question_updates, normalize_sequence_question,
    validate_generated_questions, normalize_practice_question_for_import,
)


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
        self.assertEqual(q["matching_rows"][0]["left"], "Gladiolus")
        self.assertEqual(q["matching_rows"][0]["right"], "Caryophyllaceae")
        self.assertEqual(q["matching_rows"][2]["right"], "Iridaceae")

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

    def test_lettered_stem_lists_before_choose_instruction_are_not_options(self):
        raw = """Q9. Which diseases are favoured by acidic soils?
A. Bacterial wilt of potato
B. Common scab of potato
C. Take all of wheat
D. Clubroot of cabbage
E. Cotton wilt
Choose the correct answer from the options given below:
(1) B and C only
(2) A and D only
(3) A, D and E only
(4) B and E only
"""
        q = parse_question_text(raw)["questions"][0]
        self.assertEqual(len(q["options"]), 4)
        self.assertIn("Cotton wilt", q["question"])
        self.assertEqual(q["options"][2], "A, D and E only")

    def test_inline_lettered_stem_list_before_choose_instruction_is_not_an_option(self):
        raw = """Q14. Arrange the apple root stocks according to vigour.
A. M.9 B. M.27 C. M.111 D. Morton 793
Choose the correct answer from the options given below:
(1) A, B, C, D
(2) B, A, C, D
(3) C, D, B, A
(4) D, C, A, B
"""
        q = parse_question_text(raw)["questions"][0]
        self.assertEqual(len(q["options"]), 4)
        self.assertIn("M.111", q["question"])
        self.assertEqual(q["options"][1], "B, A, C, D")

    def test_sequence_steps_stay_in_stem_and_only_four_orders_become_options(self):
        raw = """Q34. Arrange the papaya post-harvest steps in the correct operational sequence.
1. Harvest fruits at the colour-break stage.
2. Apply hot-water treatment followed by hydro-cooling.
3. Grade by size and pack in cushioned cartons.
4. Store or ship under recommended temperature and humidity.
(1) 2 → 3 → 4 → 1
(2) 4 → 2 → 3 → 1
(3) 1 → 2 → 3 → 4
(4) 2 → 4 → 3 → 1
Answer: 3
"""
        q = parse_question_text(raw)["questions"][0]
        self.assertEqual(len(q["options"]), 4)
        self.assertEqual(q["correct"], 2)
        self.assertIn("1. Harvest fruits", q["question"])
        self.assertIn("4. Store or ship", q["question"])
        self.assertTrue(all("Harvest fruits" not in option for option in q["options"]))

    def test_interleaved_sequence_steps_are_moved_into_stem_and_answer_index_is_remapped(self):
        question = "Arrange the following operations in the correct sequence."
        options = [
            "2 → 3 → 4 → 1",
            "Harvest carefully at colour break",
            "4 → 2 → 3 → 1",
            "Store or ship at recommended conditions",
            "3 → 2 → 1 → 4",
            "Apply hot water dip and hydro-cooling",
            "Grade by uniform size and pack",
            "2 → 4 → 3 → 1",
        ]
        repaired_question, repaired_options, repaired_correct = normalize_sequence_question(
            question, options, 4
        )
        self.assertEqual(len(repaired_options), 4)
        self.assertEqual(repaired_options[2], "3 → 2 → 1 → 4")
        self.assertEqual(repaired_correct, 2)
        self.assertIn("1. Harvest carefully", repaired_question)
        self.assertIn("4. Grade by uniform size", repaired_question)

    def test_generated_questions_require_four_choices(self):
        generated = {"questions": [{
            "question": "Which fruit is a berry?",
            "options": ["Apple", "Guava", "Mango"],
            "correct": 1,
        }]}
        with self.assertRaises(ValueError):
            validate_generated_questions(generated, 1)

    def test_prime_statement_questions_without_choose_line_keep_a_to_d_options(self):
        raw = """Q4. Statement 1: Guava is predominantly self-pollinated.
Statement 2: Seedless cultivars are autotriploids.
A) Both statements are correct
B) Both statements are incorrect
C) Statement 1 is correct, but 2 is incorrect
D) Statement 1 is incorrect, but 2 is correct
Explanation: The source explanation follows.
"""
        q = parse_question_text(raw)["questions"][0]
        self.assertEqual(len(q["options"]), 4)
        self.assertEqual(q["options"][0], "Both statements are correct")
        self.assertIn("Statement 2:", q["question"])
        self.assertIn("source explanation", q["explanation"])

    def test_prime_matching_questions_without_choose_line_parse_four_choices(self):
        raw = """Q8. Match the ICAR-IIHR Guava Variety/Hybrid with its Parentage:
List I. List II
A. Arka Mridula 1. Kamsari x Purple Local
B. Arka Amulya 2. Purple Local x Allahabad Safeda
C. Arka Kiran 3. Open-pollinated selection
D. Arka Poorna 4. Allahabad Safeda x Triploid
A) A-1, B-2, C-3, D-4
B) A-3, B-4, C-1, D-2
C) A-4, B-3, C-2, D-1
D) A-2, B-1, C-4, D-3
Explanation: Matching rationale.
"""
        q = parse_question_text(raw)["questions"][0]
        self.assertEqual(len(q["options"]), 4)
        self.assertEqual(q["options"][0], "A-1, B-2, C-3, D-4")
        self.assertEqual(q["matching_rows"][0]["left"], "Arka Mridula")
        self.assertEqual(q["matching_rows"][0]["right"], "Kamsari x Purple Local")
        self.assertIn("Matching rationale", q["explanation"])


    def test_vertical_matching_fruit_lists_are_structured_side_by_side(self):
        raw = """Q5. Match the fruit crops in List I with their botanical fruit types in List II.
List I: Fruit List II: Fruit type
A. Apple
B. Orange
C. Pineapple
D. Strawberry
1. Hesperidium
2. Pome
3. Sorosis
4. Aggregate accessory fruit
Select the correct answer:
A) A-2, B-1, C-3, D-4
B) A-1, B-2, C-4, D-3
C) A-3, B-4, C-1, D-2
D) A-4, B-3, C-2, D-1
Answer: A
"""
        q = parse_question_text(raw)["questions"][0]
        self.assertEqual(len(q["options"]), 4)
        self.assertEqual(q["correct"], 0)
        self.assertEqual(q["matching_rows"][0]["left"], "Apple")
        self.assertEqual(q["matching_rows"][0]["right"], "Hesperidium")
        self.assertEqual(q["matching_rows"][3]["right"], "Aggregate accessory fruit")
        self.assertEqual(q["list1_title"], "List I: Fruit")
        self.assertEqual(q["list2_title"], "List II: Fruit type")

    def test_upload_parser_can_keep_duplicate_questions_from_source(self):
        raw = """Q1. Which crop is called the king of fruits?
A) Apple
B) Mango
C) Guava
D) Banana
Answer: B

Q2. Which crop is called the king of fruits?
A) Apple
B) Mango
C) Guava
D) Banana
Answer: B
"""
        result = parse_question_text(raw, deduplicate=False)
        self.assertEqual(result["parsed"], 2)
        self.assertEqual(len(result["questions"]), 2)


    def test_preformatted_matching_table_is_recovered_for_older_saved_questions(self):
        raw = """Q6. Match the fruit crops in List I with fruit types in List II.
List I | List II
A. Apple | 1. Hesperidium
B. Orange | 2. Pome
C. Pineapple | 3. Sorosis
D. Strawberry | 4. Aggregate accessory fruit
Select the correct answer:
A) A-2, B-1, C-3, D-4
B) A-1, B-2, C-4, D-3
C) A-3, B-4, C-1, D-2
D) A-4, B-3, C-2, D-1
Answer: A
"""
        q = parse_question_text(raw)["questions"][0]
        self.assertEqual(len(q["options"]), 4)
        self.assertEqual(q["matching_rows"][0]["left"], "Apple")
        self.assertEqual(q["matching_rows"][0]["right"], "Hesperidium")
        self.assertEqual(q["matching_rows"][3]["right"], "Aggregate accessory fruit")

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
        sequence_prompt = build_generation_prompt("Papaya", 5, "Hard", ["sequence"])
        self.assertIn("exactly four", sequence_prompt.lower())
        self.assertIn("numbered action", sequence_prompt.lower())

    def test_bulk_edit_updates_answers_explanations_and_metadata(self):
        rows = [
            {"question_id": "q-1", "question_json": json.dumps({
                "question": "Which is a berry?",
                "options": ["Apple", "Guava", "Mango", "Banana"],
                "answer_missing": True,
            })},
            {"question_id": "q-2", "question_json": json.dumps({
                "question": "Which is a drupe?",
                "options": ["Peach", "Guava", "Grape", "Papaya"],
            })},
        ]
        plan = prepare_bulk_question_updates(rows, {
            "correct": 1,
            "explanation": "  Guava is a berry.  ",
            "book_tag": "  NCERT  ",
            "book_author": "Author A",
        })
        self.assertEqual(plan["correct_updated"], True)
        self.assertEqual(plan["explanation_updated"], True)
        self.assertEqual(len(plan["updates"]), 2)
        for encoded, _ in plan["updates"]:
            question = json.loads(encoded)
            self.assertEqual(question["correct"], 1)
            self.assertEqual(question["explanation"], "Guava is a berry.")
            self.assertEqual(question["book_tag"], "NCERT")
            self.assertNotIn("answer_missing", question)

    def test_bulk_edit_rejects_boolean_as_correct_answer(self):
        rows = [{"question_id": "q-1", "question_json": '{"options":["A","B"]}'}]
        with self.assertRaises(BulkQuestionEditError) as caught:
            prepare_bulk_question_updates(rows, {"correct": True})
        self.assertEqual(caught.exception.code, "invalid_correct_answer")

    def test_bulk_edit_rejects_entire_batch_if_one_answer_is_out_of_range(self):
        rows = [
            {"question_id": "q-valid", "question_json": '{"options":["A","B","C","D"]}'},
            {"question_id": "q-short", "question_json": '{"options":["A","B"]}'},
        ]
        with self.assertRaises(BulkQuestionEditError) as caught:
            prepare_bulk_question_updates(rows, {"correct": 2})
        self.assertEqual(caught.exception.code, "correct_answer_out_of_range")
        self.assertEqual(caught.exception.details["question_id"], "q-short")
        self.assertEqual(caught.exception.details["option_count"], 2)

    def test_bulk_edit_can_clear_metadata_and_turn_golden_off(self):
        rows = [{"question_id": "q-1", "question_json": json.dumps({
            "options": ["A", "B"],
            "book_tag": "Old Book",
            "is_golden": True,
        })}]
        plan = prepare_bulk_question_updates(rows, {"book_tag": "", "is_golden": False})
        question = json.loads(plan["updates"][0][0])
        self.assertNotIn("book_tag", question)
        self.assertTrue(plan["golden_updated"])
        self.assertIs(plan["is_golden"], False)

    def test_bulk_edit_requires_at_least_one_change(self):
        rows = [{"question_id": "q-1", "question_json": '{"options":["A","B"]}'}]
        with self.assertRaises(BulkQuestionEditError) as caught:
            prepare_bulk_question_updates(rows, {})
        self.assertEqual(caught.exception.code, "no_bulk_changes")


    def test_litchi_matching_layout_preserves_both_lists_and_four_mapping_choices(self):
        from question_studio import parse_question_text

        source = """Match the Litchi Cultivar with its Major Growing State in India:
List I (Cultivar) List II (Primary State)
A. Shahi &amp; China 1. West Bengal
B. Bombai &amp; Elaichi 2. Punjab &amp; Uttarakhand
C. Calcuttia 3. Bihar
D. Bilati &amp; Piazi 4. Assam
Options:
A) A-3, B-1, C-2, D-4
B) A-1, B-2, C-3, D-4
C) A-4, B-3, C-1, D-2
D) A-2, B-4, C-3, D-1
Answer: A
Explanation: Each litchi belt favors adapted cultivars."""

        parsed = parse_question_text(source, deduplicate=False)["questions"]
        self.assertEqual(len(parsed), 1)
        question = parsed[0]
        self.assertEqual(len(question.get("matching_rows", [])), 4)
        self.assertEqual(len(question["options"]), 4)
        self.assertEqual(question["options"][0], "A-3, B-1, C-2, D-4")
        self.assertEqual(question["correct"], 0)
        self.assertIn("Shahi", question["matching_rows"][0]["left"])
        self.assertIn("West Bengal", question["matching_rows"][0]["right"])


    def test_manual_flashcard_requires_front_and_back_and_needs_no_correct_answer(self):
        question, duplicate_probe = normalize_practice_question_for_import(
            {"front": "What is parthenocarpy?", "back": "Fruit development without fertilization."},
            "flashcard",
        )
        self.assertEqual(question["question"], "What is parthenocarpy?")
        self.assertEqual(question["front"], "What is parthenocarpy?")
        self.assertEqual(question["back"], "Fruit development without fertilization.")
        self.assertEqual(duplicate_probe["options"], ["Fruit development without fertilization."])
        with self.assertRaisesRegex(ValueError, "Front and Back"):
            normalize_practice_question_for_import({"front": "Question only"}, "flashcard")

    def test_true_false_accepts_boolean_answer_and_adds_standard_options(self):
        question, _ = normalize_practice_question_for_import(
            {"question": "Guava is a berry.", "correct": True}, "truefalse"
        )
        self.assertEqual(question["options"], ["True", "False"])
        self.assertEqual(question["correct"], 0)
        question, _ = normalize_practice_question_for_import(
            {"question": "Mango is a pome.", "correct": False}, "truefalse"
        )
        self.assertEqual(question["correct"], 1)

    def test_mcq_answer_letter_is_normalized_and_validated(self):
        question, _ = normalize_practice_question_for_import(
            {"question": "Which is a berry?", "options": ["Apple", "Guava", "Mango", "Banana"], "correct": "B"},
            "mcq",
        )
        self.assertEqual(question["correct"], 1)
        with self.assertRaisesRegex(ValueError, "Correct answer"):
            normalize_practice_question_for_import(
                {"question": "Which is a berry?", "options": ["Apple", "Guava"], "answer_missing": True},
                "mcq",
            )

    def test_origin_question_requires_options_and_a_valid_correct_answer(self):
        question, _ = normalize_practice_question_for_import(
            {"question": "Which is the centre of origin of mango?", "crop": "Mango", "origin": "Indo-Burma", "options": ["Indo-Burma", "Brazil", "China", "Japan"], "correct": 0},
            "origin",
        )
        self.assertEqual(question["correct"], 0)
        self.assertEqual(question["crop"], "Mango")
        with self.assertRaisesRegex(ValueError, "options"):
            normalize_practice_question_for_import(
                {"question": "Which is the centre of origin of mango?", "crop": "Mango", "origin": "Indo-Burma", "options": [], "correct": 0},
                "origin",
            )

if __name__ == "__main__":
    unittest.main()


class QuestionStudioMetadataImportTests(unittest.TestCase):
    def test_tag_after_reference_is_saved_as_question_tag(self):
        raw = """Q1. Which statement about guava is correct?
A. Guava is a berry
B. Guava is a drupe
C. Guava is a pome
D. Guava is a capsule
Answer: A
Reference: Horticulture Handbook, page 42 | Tag: V. Imp.
"""
        q = parse_question_text(raw)["questions"][0]
        self.assertEqual(q["reference"], "Horticulture Handbook, page 42")
        self.assertEqual(q["tag"], "V. Imp.")
        self.assertEqual(q["admin_tag"], "V. Imp.")
        self.assertTrue(q["admin_tag_enabled"])

    def test_tag_on_own_line_is_saved_and_question_type_heading_is_ignored(self):
        raw = """Q1. Which is a climacteric fruit?
1. (Questions direct)
A. Mango
B. Grape
C. Citrus
D. Litchi
Answer: A
Reference: Standard Horticulture
Tag: Prediction JRF/SRF
"""
        q = parse_question_text(raw)["questions"][0]
        self.assertEqual(q["question"], "Which is a climacteric fruit?")
        self.assertEqual(q["tag"], "Prediction JRF/SRF")
        self.assertNotIn("Questions direct", q["question"])


    def test_plum_pdf_sample_extracts_tags_and_ignores_question_format_labels(self):
        raw = """Horticulture Master Prime
Category: Fruit Science | Topic: Plum | Total Questions: 3
Q1. [Direct]
Tag: V. Imp.
Natural interspecific hybridization gave rise to which cultivated allohexaploid plum species?
A) Prunus salicina
B) Prunus domestica
C) Prunus americana
D) Prunus cerasifera
Answer: B
Explanation: European plum is an allohexaploid.
Reference: ICAR Handbook of Horticulture; Chadha, K.L. | Tag: V. Imp.

Q2. [Direct]
Tag: Imp.
Where is the primary centre of origin of Japanese plum?
A) Japan
B) Iran
C) China
D) Italy
Answer: C
Reference: Bose, T.K. — Fruits: Tropical and Subtropical

Q3. [Matching]
Tag: Prediction JRF
Match List I (Plum Species) with List II (Botanical Identity):
List I
A. Prunus domestica
B. Prunus insititia
C. Prunus cerasifera
D. Prunus spinosa
List II
1. European hexaploid plum
2. Damson or Bullace plum
3. Diploid Myrobalan cherry plum
4. Tetraploid sloe or blackthorn
A) A-1, B-2, C-3, D-4
B) A-2, B-1, C-4, D-3
C) A-3, B-4, C-1, D-2
D) A-4, B-3, C-2, D-1
Answer: A
Reference: Westwood, M.N. — Temperate-Zone Pomology
"""
        result = parse_question_text(raw, deduplicate=False)
        self.assertEqual(result["parsed"], 3)
        q1, q2, q3 = result["questions"]
        self.assertEqual(q1["tag"], "V. Imp.")
        self.assertEqual(q1["reference"], "ICAR Handbook of Horticulture; Chadha, K.L.")
        self.assertEqual(q2["tag"], "Imp.")
        self.assertEqual(q3["tag"], "Prediction JRF")
        self.assertEqual(q3["correct"], 0)
        self.assertEqual(len(q3["options"]), 4)
        for question in result["questions"]:
            self.assertTrue(question["admin_tag_enabled"])
            self.assertNotRegex(question["question"], r"\\[(?:Direct|Matching)\\]")
            self.assertNotIn("Questions direct", question["question"])
