import gzip
import hashlib
import json
import os
import sqlite3
import tempfile
import unittest

from staging_jitendra_seed import seed_staging_jitendra_series_from_repo


FAMILY_SEQUENCE = (
    ["direct"] * 59 + ["matching"] * 10 + ["sequence"] * 3
    + ["assertion_reason"] * 2 + ["statement_combination"]
)


def make_bundle():
    sets = []
    manifest_sets = []
    for number in range(1, 9):
        questions = []
        for index, family in enumerate(FAMILY_SEQUENCE, 1):
            questions.append({
                "question": f"Set {number} question {index}?",
                "options": ["A", "B", "C", "D"],
                "correct": 1,
                "explanation": "A source-backed explanation.",
                "question_id": f"BHJS-S{number:02d}-Q{index:03d}",
                "format_family": family,
                "book_title": "Basic Horticulture — Jitendra Singh",
                "page_reference": "Basic Horticulture — Jitendra Singh, printed p. 1.",
                "reference_pages": [1],
            })
        data = {
            "series_code": "BASIC_HORTICULTURE_JITENDRA_SINGH_2026",
            "status": "draft",
            "set_number": number,
            "title": f"Basic Horticulture · Set {number:02d}",
            "duration_minutes": 100,
            "difficulty_label": "Moderate",
            "coverage": "Sample chapters",
            "printed_page_coverage": "1–10",
            "questions": questions,
        }
        sets.append(data)
        encoded = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
        compressed = gzip.compress(encoded, mtime=0)
        manifest_sets.append({
            "set_number": number,
            "file": f"set-{number:02d}.json.gz",
            "sha256": hashlib.sha256(encoded).hexdigest(),
            "gzip_sha256": hashlib.sha256(compressed).hexdigest(),
            "questions": 75,
            "title": data["title"],
            "pages": "1–10",
        })

    return {
        "series_code": "BASIC_HORTICULTURE_JITENDRA_SINGH_2026",
        "source_status": "DRAFT_NOT_PUBLISHED",
        "total_sets": 8,
        "questions_per_set": 75,
        "total_questions": 600,
        "sets": sets,
    }, manifest_sets


class JitendraSeedTests(unittest.TestCase):
    def _fixture(self, root):
        folder = os.path.join(root, "backups", "basic_horticulture_jitendra_singh_2026")
        os.makedirs(folder)
        bundle, entries = make_bundle()
        manifest = {
            "series_code": "BASIC_HORTICULTURE_JITENDRA_SINGH_2026",
            "source_status": "DRAFT_NOT_PUBLISHED",
            "total_sets": 8,
            "questions_per_set": 75,
            "total_questions": 600,
            "sets": entries,
        }
        for index, data in enumerate(bundle["sets"], 1):
            encoded = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
            compressed = gzip.compress(encoded, mtime=0)
            with open(os.path.join(folder, f"set-{index:02d}.json.gz"), "wb") as handle:
                handle.write(compressed)
        with open(os.path.join(folder, "manifest.json"), "w", encoding="utf-8") as handle:
            json.dump(manifest, handle)
        return folder

    def _db(self, root):
        path = os.path.join(root, "staging.sqlite3")
        with sqlite3.connect(path) as connection:
            connection.execute(
                "CREATE TABLE mock_tests (test_id TEXT PRIMARY KEY,status TEXT NOT NULL,"
                "starts_at TEXT,data TEXT NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL)"
            )
            connection.execute(
                "INSERT INTO mock_tests VALUES(?,?,?,?,?,?)",
                ("unrelated", "published", None, '{"title":"Keep"}', "1", "1"),
            )
        return path

    def test_publishes_exactly_eight_premium_sets_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as root:
            self._fixture(root)
            path = self._db(root)
            first = seed_staging_jitendra_series_from_repo(path, root)
            second = seed_staging_jitendra_series_from_repo(path, root)
            self.assertEqual(first["inserted_sets"], 8)
            self.assertEqual(second["inserted_sets"], 0)
            self.assertEqual(second["unchanged_sets"], 8)
            with sqlite3.connect(path) as connection:
                rows = connection.execute(
                    "SELECT status,data FROM mock_tests WHERE test_id LIKE 'basic_horticulture_jitendra_singh_2026_set_%'"
                ).fetchall()
                unrelated = connection.execute(
                    "SELECT status,data FROM mock_tests WHERE test_id='unrelated'"
                ).fetchone()
            self.assertEqual(len(rows), 8)
            self.assertTrue(all(status == "published" for status, _ in rows))
            data = json.loads(rows[0][1])
            self.assertEqual(data["access_tier"], "premium")
            self.assertEqual(len(data["questions"]), 75)
            self.assertEqual(data["questions"][0]["id"], "BHJS-S01-Q001")
            self.assertEqual(unrelated, ("published", '{"title":"Keep"}'))

    def test_rejects_tampered_compressed_backup_before_database_write(self):
        with tempfile.TemporaryDirectory() as root:
            folder = self._fixture(root)
            with open(os.path.join(folder, "set-03.json.gz"), "ab") as handle:
                handle.write(b"tamper")
            path = self._db(root)
            with self.assertRaisesRegex(ValueError, "checksum"):
                seed_staging_jitendra_series_from_repo(path, root)
            with sqlite3.connect(path) as connection:
                count = connection.execute(
                    "SELECT COUNT(*) FROM mock_tests WHERE test_id LIKE 'basic_horticulture_jitendra_singh_2026_set_%'"
                ).fetchone()[0]
            self.assertEqual(count, 0)

    def test_refuses_to_overwrite_unrelated_existing_test_id(self):
        with tempfile.TemporaryDirectory() as root:
            self._fixture(root)
            path = self._db(root)
            with sqlite3.connect(path) as connection:
                connection.execute(
                    "INSERT INTO mock_tests VALUES(?,?,?,?,?,?)",
                    ("basic_horticulture_jitendra_singh_2026_set_01", "published", None,
                     '{"title":"Not this series"}', "1", "1"),
                )
            with self.assertRaisesRegex(RuntimeError, "unrelated"):
                seed_staging_jitendra_series_from_repo(path, root)


if __name__ == "__main__":
    unittest.main()
