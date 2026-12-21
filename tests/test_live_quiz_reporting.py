import unittest

from live_quiz_reporting import build_live_quiz_ranking, normalize_word_report_branding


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


if __name__ == "__main__":
    unittest.main()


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
        self.assertEqual(settings["footer"], "Conducted by Horticulture Master")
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
        self.assertEqual(settings["footer"], "Conducted by Horticulture Master")


if __name__ == "__main__":
    unittest.main()
