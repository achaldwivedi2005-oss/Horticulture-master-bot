import base64
import os
import tempfile
import unittest

import fitz

from live_quiz_pdf import sync_create_pdf_report


class CombinedLiveQuizPdfTests(unittest.TestCase):
    def test_combined_report_contains_report_card_question_bank_and_clickable_qrs(self):
        quiz = {
            "subject": "Fruit Science",
            "topic": "Jack fruit",
            "title": "Fruit Science - Jack fruit",
            "timer": 30,
            "mark_correct": 4,
            "mark_wrong": -1,
        }
        questions = [
            {
                "question": "Which part of jackfruit is edible?",
                "options": ["Arils", "Roots", "Bark", "Leaves"],
                "correct": 0,
                "explanation": "The fleshy arils are eaten.",
            },
            {
                "question": "Match the following:",
                "matching_rows": [
                    {"left_marker": "A", "left": "Mango", "right_marker": "1", "right": "Anacardiaceae"},
                    {"left_marker": "B", "left": "Jackfruit", "right_marker": "2", "right": "Moraceae"},
                ],
                "list1_title": "List I",
                "list2_title": "List II",
                "options": ["A-1, B-2", "A-2, B-1", "A-1, B-1", "A-2, B-2"],
                "correct": 0,
                "explanation": "Mango belongs to Anacardiaceae and jackfruit belongs to Moraceae.",
            },
        ]
        ranking = [
            {"uid": "1", "name": "Learner One", "score": 8, "correct": 2, "wrong": 0, "fast": 1, "time": 16.2}
        ]
        links = [
            {"label": "WhatsApp Group", "url": "https://chat.whatsapp.com/example"},
            {"label": "Telegram Group", "url": "https://t.me/example_group"},
            {"label": "Telegram Channel", "url": "https://t.me/example_channel"},
        ]

        with tempfile.TemporaryDirectory() as temp_dir:
            signature_path = os.path.join(temp_dir, "question-signature.png")
            with open(signature_path, "wb") as signature_file:
                signature_file.write(base64.b64decode(
                    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+nm4kAAAAASUVORK5CYII="
                ))
            pdf = sync_create_pdf_report(
                quiz,
                questions,
                ranking,
                [],
                None,
                None,
                links,
                True,
                signature_path,
            )
        self.assertIsNotNone(pdf)
        data = pdf.getvalue()
        self.assertTrue(data.startswith(b"%PDF"))

        document = fitz.open(stream=data, filetype="pdf")
        try:
            text = "\n".join(page.get_text() for page in document)
            self.assertIn("FULL QUIZ REPORT CARD", text)
            self.assertIn("LEADERBOARD", text)
            self.assertIn("Horticulture Master Question Bank", text)
            self.assertIn("Jack fruit", text)
            self.assertIn("WhatsApp Group", text)
            self.assertIn("Telegram Group", text)
            self.assertIn("Telegram Channel", text)
            self.assertNotIn("SimpleDocTemplate", text)
            self.assertLess(text.index("FULL QUIZ REPORT CARD"), text.index("JOIN OFFICIAL PLATFORM"))
            self.assertLess(text.index("JOIN OFFICIAL PLATFORM"), text.index("Horticulture Master Question Bank"))
            for page in document:
                self.assertIn("Conducted by Horticulture Master Team", page.get_text())
            self.assertTrue(document[-1].get_images(full=True), "Admin signature image should finish the question bank")
            links_found = [link for page in document for link in page.get_links()]
            targets = {link.get("uri") for link in links_found if link.get("uri")}
            self.assertTrue({item["url"] for item in links}.issubset(targets))
        finally:
            document.close()


    def test_missing_topic_uses_readable_general_fallback(self):
        links = [
            {"label": "WhatsApp Group", "url": "https://chat.whatsapp.com/example"},
            {"label": "Telegram Group", "url": "https://t.me/example_group"},
            {"label": "Telegram Channel", "url": "https://t.me/example_channel"},
        ]
        pdf = sync_create_pdf_report(
            {"subject": "Fruit Science", "topic": ""},
            [],
            [],
            [],
            None,
            None,
            links,
            True,
        )
        self.assertIsNotNone(pdf)
        document = fitz.open(stream=pdf.getvalue(), filetype="pdf")
        try:
            text = "\n".join(page.get_text() for page in document)
            self.assertIn("Fruit Science", text)
            self.assertIn("General", text)
        finally:
            document.close()


if __name__ == "__main__":
    unittest.main()
