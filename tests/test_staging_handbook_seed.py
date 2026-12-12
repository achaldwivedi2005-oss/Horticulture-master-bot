import json
import os
import sqlite3
import tempfile
import unittest

from staging_handbook_seed import seed_staging_handbook_series_from_repo


GROUPS = {
    "Basic Horticulture": ("basic_horticulture.json", 6),
    "Pomology": ("pomology.json", 9),
    "Olericulture": ("olericulture.json", 8),
}


def make_question():
    return {
        "question": "Which option identifies the correct horticultural practice?",
        "options": ["Practice A", "Practice B", "Practice C", "Practice D"],
        "correct": 1,
        "explanation": "The selected practice is supported by the source.",
        "page_reference": "Handbook of Horticulture, printed p. 47.",
        "reference_pages": [47],
    }


class StagingHandbookSeedTests(unittest.TestCase):
    def _make_fixture(self, root, add_page_number=False):
        folder = os.path.join(
            root, "backups", "handbook_horticulture_2026_supabase_snapshot_2026-12-13"
        )
        os.makedirs(folder, exist_ok=True)
        manifest = {
            "total_sets": 23,
            "total_questions": 1380,
        }
        with open(os.path.join(folder, "manifest.json"), "w", encoding="utf-8") as handle:
            json.dump(manifest, handle)

        global_number = 0
        for group, (filename, count) in GROUPS.items():
            sets = []
            for number in range(1, count + 1):
                global_number += 1
                questions = [make_question() for _ in range(60)]
                if add_page_number and global_number == 1:
                    questions[0]["options"][0] = "See page 47 for this answer"
                sets.append({
                    "test_id": f"hm_handbook_2026_test_{global_number:02d}",
                    "status": "published",
                    "data": {
                        "series_group": group,
                        "set_number": number,
                        "title": f"{group} Set {number}",
                        "questions": questions,
                    },
                })
            with open(os.path.join(folder, filename), "w", encoding="utf-8") as handle:
                json.dump({
                    "snapshot_kind": "read_only_published_mock_tests_backup",
                    "group": group,
                    "total_sets": count,
                    "total_questions": count * 60,
                    "sets": sets,
                }, handle)

    def test_seeds_all_sets_once_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as root:
            self._make_fixture(root)
            db_path = os.path.join(root, "staging.sqlite3")
            with sqlite3.connect(db_path) as connection:
                connection.execute(
                    "CREATE TABLE mock_tests (test_id TEXT PRIMARY KEY, status TEXT NOT NULL, "
                    "starts_at TEXT, data TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL)"
                )

            first = seed_staging_handbook_series_from_repo(db_path, root)
            second = seed_staging_handbook_series_from_repo(db_path, root)
            self.assertEqual(first["sets"], 23)
            self.assertEqual(first["questions"], 1380)
            self.assertEqual(first["inserted_sets"], 23)
            self.assertEqual(second["inserted_sets"], 0)
            self.assertEqual(second["updated_sets"], 0)
            self.assertEqual(second["unchanged_sets"], 23)
            with sqlite3.connect(db_path) as connection:
                self.assertEqual(
                    connection.execute("SELECT COUNT(*) FROM mock_tests").fetchone()[0], 23
                )

    def test_updates_existing_set_when_github_snapshot_changes(self):
        with tempfile.TemporaryDirectory() as root:
            self._make_fixture(root)
            db_path = os.path.join(root, "staging.sqlite3")
            with sqlite3.connect(db_path) as connection:
                connection.execute(
                    "CREATE TABLE mock_tests (test_id TEXT PRIMARY KEY, status TEXT NOT NULL, "
                    "starts_at TEXT, data TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL)"
                )

            first = seed_staging_handbook_series_from_repo(db_path, root)
            self.assertEqual(first["inserted_sets"], 23)

            snapshot_path = os.path.join(
                root, "backups", "handbook_horticulture_2026_supabase_snapshot_2026-12-13",
                "basic_horticulture.json"
            )
            with open(snapshot_path, "r", encoding="utf-8") as handle:
                bundle = json.load(handle)
            bundle["sets"][0]["data"]["questions"][0]["options"][0] = "Updated balanced option"
            with open(snapshot_path, "w", encoding="utf-8") as handle:
                json.dump(bundle, handle)

            second = seed_staging_handbook_series_from_repo(db_path, root)
            self.assertEqual(second["inserted_sets"], 0)
            self.assertEqual(second["updated_sets"], 1)
            self.assertEqual(second["unchanged_sets"], 22)
            with sqlite3.connect(db_path) as connection:
                row = connection.execute(
                    "SELECT data FROM mock_tests WHERE test_id=?",
                    ("hm_handbook_2026_test_01",)
                ).fetchone()
            saved = json.loads(row[0])
            self.assertEqual(saved["questions"][0]["options"][0], "Updated balanced option")

    def test_rejects_page_numbers_inside_question_options(self):
        with tempfile.TemporaryDirectory() as root:
            self._make_fixture(root, add_page_number=True)
            db_path = os.path.join(root, "staging.sqlite3")
            with sqlite3.connect(db_path) as connection:
                connection.execute(
                    "CREATE TABLE mock_tests (test_id TEXT PRIMARY KEY, status TEXT NOT NULL, "
                    "starts_at TEXT, data TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL)"
                )
            with self.assertRaisesRegex(ValueError, "page number"):
                seed_staging_handbook_series_from_repo(db_path, root)


if __name__ == "__main__":
    unittest.main()
