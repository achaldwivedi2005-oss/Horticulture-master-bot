import unittest

from live_quiz_reporting import (
    build_live_quiz_ranking,
    build_live_quiz_document_plan,
    build_live_quiz_unauthenticated_rows,
    build_whatsapp_qr_png,
    build_official_platform_links,
    normalize_word_report_branding,
    promote_unauthenticated_player,
    record_unauthenticated_answer,
    serialize_telegram_entities,
    append_compact_question_bank,
)


class LiveQuizRankingTests(unittest.TestCase):
    def test_verified_subscribers_include_zero_score_rows(self):
        players = {
            "101": {"name": "A", "score": 8, "correct": 2, "wrong": 0, "fast_count": 1, "time_taken": 12},
        }
        participants = {
            "101": {"name": "A", "channel_required": True, "channel_member": True, "eligibility": "eligible"},
            "102": {"name": "B", "channel_required": True, "channel_member": True, "eligibility": "eligible"},
        }

        rows = build_live_quiz_ranking(players, participants)

        self.assertEqual([row["uid"] for row in rows], ["101", "102"])
        self.assertEqual(rows[1]["name"], "B")
        self.assertEqual(rows[1]["score"], 0)
        self.assertEqual(rows[1]["correct"], 0)
        self.assertEqual(rows[1]["wrong"], 0)

    def test_non_subscribers_are_excluded(self):
        participants = {
            "101": {"name": "Joined", "channel_required": True, "channel_member": True, "eligibility": "eligible"},
            "102": {"name": "Not joined", "channel_required": True, "channel_member": False, "eligibility": "not_verified"},
        }

        rows = build_live_quiz_ranking({}, participants)

        self.assertEqual([row["uid"] for row in rows], ["101"])

    def test_unavailable_channel_check_is_not_assumed_to_be_subscription(self):
        participants = {
            "101": {"name": "Unknown", "channel_required": True, "channel_member": None, "eligibility": "verification_unavailable"},
        }

        self.assertEqual(build_live_quiz_ranking({}, participants), [])

    def test_verified_score_metrics_are_preserved_and_sorted(self):
        players = {
            "101": {"score": 9, "correct": 3, "wrong": 0, "fast_count": 2, "time_taken": 21},
            "102": {"score": 9, "correct": 2, "wrong": 1, "fast_count": 1, "time_taken": 14},
        }
        participants = {
            "101": {"name": "Later", "channel_required": True, "channel_member": True},
            "102": {"name": "Faster", "channel_required": True, "channel_member": True},
        }

        rows = build_live_quiz_ranking(players, participants)

        self.assertEqual([row["uid"] for row in rows], ["102", "101"])
        self.assertEqual(rows[0]["correct"], 2)
        self.assertEqual(rows[0]["wrong"], 1)
        self.assertEqual(rows[0]["fast"], 1)

    def test_legacy_session_without_registry_keeps_scored_players(self):
        players = {"101": {"name": "Legacy", "score": 4, "correct": 1, "wrong": 0}}

        rows = build_live_quiz_ranking(players, {})

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["name"], "Legacy")
        self.assertEqual(rows[0]["score"], 4)

    def test_explicitly_unsubscribed_player_is_not_readded_from_scores(self):
        players = {"101": {"name": "Not joined", "score": 12, "correct": 3, "wrong": 0}}
        participants = {
            "101": {"name": "Not joined", "channel_required": True, "channel_member": False, "eligibility": "not_verified"},
        }

        self.assertEqual(build_live_quiz_ranking(players, participants), [])

class WordReportBrandingTests(unittest.TestCase):
    def test_legacy_prime_branding_is_replaced(self):
        settings = normalize_word_report_branding({
            "title": "Horticulture Master Prime",
            "header": "Horticulture Master Prime",
            "footer": "Conducted by Horticulture Master Team",
            "font": "Calibri",
        })

        self.assertEqual(settings["title"], "Horticulture Master")
        self.assertEqual(settings["header"], "")
        self.assertEqual(settings["watermark"], "")
        self.assertEqual(settings["footer"], "Conducted by Horticulture Master Team")
        self.assertEqual(settings["font"], "Calibri")

    def test_report_branding_never_contains_prime_or_star(self):
        settings = normalize_word_report_branding({
            "title": "Custom title ⭐ Horticulture Master Prime",
            "header": "Horticulture Master Prime",
            "footer": "Old credit ⭐",
        })

        self.assertNotIn("Prime", settings["title"])
        self.assertNotIn("⭐", settings["title"])
        self.assertEqual(settings["title"], "Horticulture Master")
        self.assertEqual(settings["header"], "")
        self.assertEqual(settings["watermark"], "")
        self.assertEqual(settings["footer"], "Conducted by Horticulture Master Team")




class UnauthenticatedLiveQuizReportTests(unittest.TestCase):
    def test_unsubscribed_answers_keep_all_report_metrics_without_rewards(self):
        session = {
            "mark_correct": 4,
            "mark_wrong": -1,
            "answered": {},
            "players": {},
        }
        question = {
            "question": "Which fruit is Sapota?",
            "options": ["Mango", "Sapota", "Apple", "Guava"],
            "correct": 1,
            "explanation": "Sapota is a tropical fruit.",
        }

        first = record_unauthenticated_answer(
            session, "poll-1", 201, "Guest One", 0, question, 1, 3.2,
            mark_correct=4, mark_wrong=-1, fast_threshold=5, speed_bonus_enabled=True,
        )
        second = record_unauthenticated_answer(
            session, "poll-2", 201, "Guest One", 1, question, 0, 12.5,
            mark_correct=4, mark_wrong=-1, fast_threshold=5, speed_bonus_enabled=True,
        )
        duplicate = record_unauthenticated_answer(
            session, "poll-2", 201, "Guest One", 1, question, 0, 12.5,
            mark_correct=4, mark_wrong=-1, fast_threshold=5, speed_bonus_enabled=True,
        )

        self.assertTrue(first)
        self.assertTrue(second)
        self.assertFalse(duplicate)
        row = session["unauthenticated_players"]["201"]
        self.assertEqual(row["score"], 3)
        self.assertEqual(row["correct"], 1)
        self.assertEqual(row["wrong"], 1)
        self.assertEqual(row["fast_count"], 1)
        self.assertAlmostEqual(row["time_taken"], 15.7, places=1)
        self.assertEqual(row["answered"], 2)
        self.assertEqual(session["players"], {})
        self.assertEqual(row["question_results"][0]["correct_option"], "Sapota")

    def test_unsubscribed_metrics_promote_when_member_is_verified(self):
        session = {
            "players": {},
            "unauthenticated_players": {
                "201": {
                    "name": "Guest One", "score": 7, "correct": 2, "wrong": 1,
                    "fast_count": 1, "answered": 3, "time_taken": 19.5,
                    "question_results": [{"number": 1}],
                }
            },
        }

        promoted = promote_unauthenticated_player(session, 201)

        self.assertTrue(promoted)
        self.assertNotIn("201", session["unauthenticated_players"])
        self.assertEqual(session["players"]["201"]["score"], 7)
        self.assertEqual(session["players"]["201"]["correct"], 2)
        self.assertEqual(session["players"]["201"]["wrong"], 1)
        self.assertEqual(session["players"]["201"]["fast_count"], 1)
        self.assertAlmostEqual(session["players"]["201"]["time_taken"], 19.5)
        self.assertEqual(session["players"]["201"]["question_results"], [{"number": 1}])

    def test_unauthenticated_rows_include_all_users_and_every_metric(self):
        participants = {
            str(uid): {
                "name": f"Guest {uid}",
                "channel_required": True,
                "channel_member": False,
                "eligibility": "not_verified",
            }
            for uid in range(1, 126)
        }
        participants["200"] = {
            "name": "Verification unavailable",
            "channel_required": True,
            "channel_member": None,
            "eligibility": "verification_unavailable",
        }
        participants["300"] = {
            "name": "Subscribed",
            "channel_required": True,
            "channel_member": True,
            "eligibility": "eligible",
        }
        unauth_players = {
            str(uid): {
                "score": uid,
                "correct": 5,
                "wrong": 2,
                "fast_count": 3,
                "time_taken": 22.5,
            }
            for uid in range(1, 126)
        }
        rows = build_live_quiz_unauthenticated_rows(participants, unauth_players)

        self.assertEqual(len(rows), 126)
        self.assertEqual({row["uid"] for row in rows}, {*(str(uid) for uid in range(1, 126)), "200"})
        self.assertNotIn("300", {row["uid"] for row in rows})
        first = next(row for row in rows if row["uid"] == "1")
        self.assertEqual(first["name"], "Guest 1")
        self.assertEqual(first["score"], 1)
        self.assertEqual(first["correct"], 5)
        self.assertEqual(first["wrong"], 2)
        self.assertEqual(first["fast"], 3)
        self.assertEqual(first["time"], 22.5)
        unknown = next(row for row in rows if row["uid"] == "200")
        self.assertEqual(unknown["status"], "Could not verify")

    def test_channel_placeholder_name_falls_back_to_username(self):
        rows = build_live_quiz_unauthenticated_rows(
            {
                "201": {
                    "name": "Channel",
                    "username": "orchard_user",
                    "channel_required": True,
                    "channel_member": False,
                    "eligibility": "not_verified",
                }
            },
            {},
        )

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["name"], "@orchard_user")
        self.assertEqual(rows[0]["username"], "orchard_user")

    def test_zero_answer_unsubscribed_member_is_still_listed(self):
        rows = build_live_quiz_unauthenticated_rows(
            {
                "201": {
                    "name": "No answers",
                    "channel_required": True,
                    "channel_member": False,
                    "eligibility": "not_verified",
                }
            },
            {},
        )

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["score"], 0)
        self.assertEqual(rows[0]["correct"], 0)
        self.assertEqual(rows[0]["wrong"], 0)
        self.assertEqual(rows[0]["fast"], 0)
        self.assertEqual(rows[0]["time"], 0)




class WhatsAppQrTests(unittest.TestCase):
    def test_qr_png_is_generated_from_the_group_invite_url(self):
        png = build_whatsapp_qr_png("https://chat.whatsapp.com/test-invite")

        self.assertTrue(png.startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertGreater(len(png), 1000)

    def test_repeated_official_qr_png_requests_use_the_cache(self):
        build_whatsapp_qr_png.cache_clear()
        try:
            first = build_whatsapp_qr_png("https://t.me/horticulture_master_cache_test")
            second = build_whatsapp_qr_png("https://t.me/horticulture_master_cache_test")
            self.assertIs(first, second)
            self.assertEqual(build_whatsapp_qr_png.cache_info().hits, 1)
        finally:
            build_whatsapp_qr_png.cache_clear()

    def test_qr_generation_rejects_empty_url(self):
        with self.assertRaises(ValueError):
            build_whatsapp_qr_png("")


class OfficialPlatformLinkTests(unittest.TestCase):
    def test_report_qrs_include_direct_whatsapp_group_and_channel_urls(self):
        links = build_official_platform_links(
            "https://chat.whatsapp.com/invite",
            "https://t.me/quiz_group",
            "https://t.me/official_channel",
        )
        self.assertEqual(
            links,
            [
                {"label": "WhatsApp Group", "url": "https://chat.whatsapp.com/invite"},
                {"label": "Telegram Group", "url": "https://t.me/quiz_group"},
                {"label": "Telegram Channel", "url": "https://t.me/official_channel"},
            ],
        )

    def test_report_qr_targets_require_all_three_official_urls(self):
        with self.assertRaises(ValueError):
            build_official_platform_links(
                "https://chat.whatsapp.com/invite",
                "",
                "https://t.me/official_channel",
            )


class LiveQuizDocumentPlanTests(unittest.TestCase):
    def test_report_only_goes_to_group(self):
        plan = build_live_quiz_document_plan(True, False, "word")
        self.assertEqual(plan["report_destination"], "group")
        self.assertFalse(plan["include_question_bank_in_report"])
        self.assertFalse(plan["send_separate_question_bank"])

    def test_word_question_bank_is_in_same_report_and_routes_to_channel(self):
        plan = build_live_quiz_document_plan(True, True, "word")
        self.assertTrue(plan["include_question_bank_in_report"])
        self.assertEqual(plan["report_destination"], "channel")
        self.assertFalse(plan["send_separate_question_bank"])

    def test_pdf_question_bank_is_combined_into_report_card_pdf(self):
        plan = build_live_quiz_document_plan(True, True, "pdf")
        self.assertTrue(plan["include_question_bank_in_report"])
        self.assertEqual(plan["report_destination"], "channel")
        self.assertFalse(plan["send_separate_question_bank"])
        self.assertEqual(plan["question_bank_format"], "pdf")

    def test_question_bank_without_report_goes_to_channel_in_selected_format(self):
        plan = build_live_quiz_document_plan(False, True, "pdf")
        self.assertFalse(plan["report_enabled"])
        self.assertEqual(plan["report_destination"], "group")
        self.assertTrue(plan["send_separate_question_bank"])

    def test_unknown_format_defaults_to_word(self):
        plan = build_live_quiz_document_plan(True, True, "doc")
        self.assertEqual(plan["question_bank_format"], "word")
        self.assertTrue(plan["include_question_bank_in_report"])




class TelegramEndMessageEntityTests(unittest.TestCase):
    def test_rich_text_entities_are_preserved_for_json_storage(self):
        class FakeEntity:
            def __init__(self, data):
                self.data = data
            def to_dict(self):
                return dict(self.data)

        source = [
            FakeEntity({"type": "bold", "offset": 0, "length": 4}),
            FakeEntity({"type": "blockquote", "offset": 5, "length": 8}),
            FakeEntity({"type": "text_link", "offset": 14, "length": 4, "url": "https://example.com"}),
        ]
        stored = serialize_telegram_entities(source)
        self.assertEqual([item["type"] for item in stored], ["bold", "blockquote", "text_link"])
        self.assertEqual(stored[2]["url"], "https://example.com")

    def test_empty_entities_return_an_empty_list(self):
        self.assertEqual(serialize_telegram_entities([]), [])


class CompactQuestionBankAdminMarkerTests(unittest.TestCase):
    def test_admin_marker_is_bold_dark_red_only_on_manually_marked_questions(self):
        from docx import Document
        from docx.shared import RGBColor

        document = Document()
        append_compact_question_bank(
            document,
            [
                {
                    "question": "Admin reviewed question",
                    "options": ["A", "B"],
                    "correct": 0,
                    "admin_marked": True,
                },
                {
                    "question": "Ordinary question",
                    "options": ["A", "B"],
                    "correct": 1,
                },
            ],
        )

        self.assertIn("ADMIN", document.paragraphs[0].text)
        self.assertNotIn("ADMIN", document.paragraphs[1].text)
        admin_run = next(run for run in document.paragraphs[0].runs if run.text == "ADMIN ")
        self.assertTrue(admin_run.bold)
        self.assertEqual(admin_run.font.color.rgb, RGBColor(139, 0, 0))


class CompactQuestionBankDocxTests(unittest.TestCase):
    def test_large_bank_uses_one_paragraph_per_question_and_preserves_content(self):
        from docx import Document

        document = Document()
        count = append_compact_question_bank(document, [
            {
                "question": "Which fruit is known as the king of fruits?",
                "options": ["Apple", "Mango", "Guava", "Banana"],
                "correct": "B",
                "tag": "Pomology",
                "explanation": "Mango is commonly called the king of fruits.",
            },
            {
                "question": "Which family contains guava?",
                "options": ["Rutaceae", "Myrtaceae", "Rosaceae"],
                "correct": 1,
                "explanation": "Guava belongs to Myrtaceae.",
            },
        ])

        self.assertEqual(count, 2)
        self.assertEqual(len(document.paragraphs), 2)
        rendered = "\\n".join(paragraph.text for paragraph in document.paragraphs)
        self.assertIn("Question 1:", rendered)
        self.assertIn("2. Mango", rendered)
        self.assertIn("Correct Answer: Mango", rendered)
        self.assertIn("Category/Tag: Pomology", rendered)
        self.assertIn("Explanation: Mango is commonly called the king of fruits.", rendered)
        self.assertIn("Correct Answer: Myrtaceae", rendered)


if __name__ == "__main__":
    unittest.main()
