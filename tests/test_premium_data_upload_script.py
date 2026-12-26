import json
import tempfile
import unittest
from pathlib import Path

from scripts.upload_premium_data_to_supabase import collect_sources


class PremiumUploadPlanTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.icar = self.root / "data" / "icar_phd_jrf_srf"
        self.icar.mkdir(parents=True)
        self.test_id = "icar_phd_jrf_srf__2024_fruit_science"
        self.write(self.icar / "catalog.json", {
            "total_papers": 1,
            "tests": [{"test_id": self.test_id, "file": "paper.json", "question_count": 1}],
        })
        self.write(self.icar / "paper.json", {
            "test_id": self.test_id,
            "questions": [{"id": "Q1", "question": "Q?", "options": ["a", "b"], "correct": 0}],
        })
        self.write(self.icar / "matching_overrides.json", {})
        self.write(self.root / "data" / "icar_pyq_seed.json", {
            "total_questions": 1,
            "datasets": [{"questions": [{"question": "seed"}]}],
        })

    def tearDown(self):
        self.temp.cleanup()

    @staticmethod
    def write(path, payload):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload), encoding="utf-8")

    def test_collects_only_expected_validated_json_payloads(self):
        sources = collect_sources(self.root)
        keys = [key for _, key in sources]
        self.assertEqual(keys, [
            "icar_phd_jrf_srf/catalog.json",
            "icar_phd_jrf_srf/matching_overrides.json",
            "icar_phd_jrf_srf/paper.json",
            "icar_pyq_seed.json",
        ])

    def test_rejects_paper_question_count_mismatch(self):
        self.write(self.icar / "paper.json", {"test_id": self.test_id, "questions": []})
        with self.assertRaises(ValueError):
            collect_sources(self.root)

    def test_rejects_unsafe_catalog_filename(self):
        self.write(self.icar / "catalog.json", {
            "total_papers": 1,
            "tests": [{"test_id": self.test_id, "file": "../outside.json", "question_count": 1}],
        })
        with self.assertRaises(ValueError):
            collect_sources(self.root)

    def test_rejects_seed_total_mismatch(self):
        self.write(self.root / "data" / "icar_pyq_seed.json", {
            "total_questions": 2,
            "datasets": [{"questions": [{"question": "seed"}]}],
        })
        with self.assertRaises(ValueError):
            collect_sources(self.root)


if __name__ == "__main__":
    unittest.main()
