"""Regression tests for the repository-backed Basic Horticulture series."""
import unittest

from jitendra_series_seed import load_jitendra_series_records


class JitendraSeriesSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = load_jitendra_series_records()

    def test_eight_sets_are_available_without_database_seeding(self):
        self.assertEqual(len(self.records), 8)
        self.assertEqual(
            [row["test_id"] for row in self.records],
            [
                f"basic_horticulture_jitendra_singh_2026_set_{n:02d}"
                for n in range(1, 9)
            ],
        )

    def test_all_sets_have_seventy_five_questions(self):
        counts = [len(row["data"]["questions"]) for row in self.records]
        self.assertEqual(counts, [75] * 8)
        self.assertEqual(sum(counts), 600)

    def test_records_are_published_and_grouped_as_basic_horticulture(self):
        for row in self.records:
            self.assertEqual(row["status"], "published")
            self.assertEqual(row["data"]["series_group"], "Basic Horticulture")
            self.assertEqual(row["data"]["series_category"], "General Horticulture")
            self.assertEqual(row["data"]["publication_status"], "published")


if __name__ == "__main__":
    unittest.main()
