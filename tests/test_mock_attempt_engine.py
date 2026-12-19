import random
import unittest

from mock_attempt_engine import evaluate_answer, grade_attempt, prepare_attempt, public_question


def sample_test():
    return {
        "duration_minutes": 90,
        "marking": {"correct": 4, "incorrect": 1},
        "questions": [
            {"question_id": "Q1", "question": "Q1?", "options": ["A", "B", "C", "D"], "correct": 2, "explanation": "E1"},
            {"question_id": "Q2", "question": "Q2?", "options": ["W", "X", "Y", "Z"], "correct": 0, "explanation": "E2"},
            {"question_id": "Q3", "question": "Q3?", "options": ["L", "M", "N", "O"], "correct": 3, "explanation": "E3"},
        ],
    }


class MockAttemptEngineTests(unittest.TestCase):
    def test_all_questions_default_and_question_ids_are_stable(self):
        config = prepare_attempt(sample_test(), {}, rng=random.Random(1))
        self.assertEqual(config["question_count"], 3)
        self.assertEqual([q["id"] for q in config["questions"]], ["Q1", "Q2", "Q3"])
        self.assertEqual(config["mode"], "exam")

    def test_question_count_and_duration_off_are_honoured(self):
        config = prepare_attempt(sample_test(), {
            "question_count": 2, "duration_minutes": 0, "mode": "practice",
            "marking": {"correct": 2, "incorrect": 0.5},
        }, rng=random.Random(5))
        self.assertEqual(config["question_count"], 2)
        self.assertEqual(config["duration_minutes"], 0)
        self.assertEqual(config["marking"], {"correct": 2.0, "incorrect": 0.5})
        self.assertEqual(config["mode"], "practice")

    def test_option_shuffle_remaps_the_correct_answer(self):
        config = prepare_attempt(sample_test(), {"shuffle_options": True}, rng=random.Random(2))
        for question in config["questions"]:
            self.assertEqual(question["options"][question["correct"]], sample_test()["questions"][int(question["id"][-1])-1]["options"][sample_test()["questions"][int(question["id"][-1])-1]["correct"]])

    def test_answer_feedback_and_public_question_never_reveals_the_key(self):
        question = {
            "id": "Q",
            "question": "Which?",
            "options": ["a", "b"],
            "correct": 1,
            "explanation": "Reason",
            "source_answer_note": "Official answer-key note",
        }
        public = public_question(question)
        self.assertNotIn("correct", public)
        self.assertNotIn("explanation", public)
        self.assertNotIn("source_answer_note", public)
        feedback = evaluate_answer(question, 0)
        self.assertFalse(feedback["correct"])
        self.assertEqual(feedback["correct_index"], 1)
        self.assertEqual(feedback["correct_answer"], "b")
        self.assertEqual(feedback["explanation"], "Reason")
        self.assertEqual(feedback["source_answer_note"], "Official answer-key note")

    def test_grade_attempt_returns_full_review_and_uses_configured_marks(self):
        config = prepare_attempt(sample_test(), {"marking": {"correct": 4, "incorrect": 1}})
        result, review = grade_attempt(config, {"Q1": 2, "Q2": 1}, time_taken=30)
        self.assertEqual((result["correct"], result["incorrect"], result["unattempted"]), (1, 1, 1))
        self.assertEqual(result["score"], 3)
        self.assertEqual(result["maximum"], 12)
        self.assertEqual(result["time_taken"], 30)
        self.assertEqual(len(review), 3)
        self.assertIsNone(review[2]["is_correct"])


    def test_grade_attempt_includes_source_answer_note_only_in_review(self):
        test = sample_test()
        test["questions"][0]["source_answer_note"] = "Official source answer-key note."
        config = prepare_attempt(test, {})
        public = public_question(config["questions"][0])
        self.assertNotIn("source_answer_note", public)

        _, review = grade_attempt(config, {"Q1": 2})
        self.assertEqual(review[0]["source_answer_note"], "Official source answer-key note.")


if __name__ == "__main__":
    unittest.main()
