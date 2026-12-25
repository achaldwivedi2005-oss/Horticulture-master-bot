import json
import tempfile
import unittest
from pathlib import Path

from premium_data_provider import LocalPremiumDataProvider, PremiumDataError


class LocalPremiumDataProviderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.data_dir = self.root / "data" / "icar_phd_jrf_srf"
        self.data_dir.mkdir(parents=True)
        self.provider = LocalPremiumDataProvider(self.root)

    def tearDown(self):
        self.temp.cleanup()

    def write_json(self, path, payload):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload), encoding="utf-8")

    def write_paper_fixture(self):
        test_id = "icar_phd_jrf_srf__2024_fruit_science"
        self.write_json(self.data_dir / "catalog.json", {
            "tests": [{"test_id": test_id, "file": "paper.json", "question_count": 1}]
        })
        self.write_json(self.data_dir / "paper.json", {
            "test_id": test_id,
            "questions": [{
                "id": "Q1",
                "question": "Match the following",
                "options": ["1", "2"],
                "correct": 0,
                "explanation": "Original explanation",
                "matching_rows": ["raw"],
            }]
        })
        self.write_json(self.data_dir / "matching_overrides.json", {
            "2024_fruit_science": {
                "Q1": [["A1", "A2", "A3", "A4"], ["B1", "B2", "B3", "B4", "B5"]]
            }
        })
        return test_id

    def test_catalog_preserves_existing_shape(self):
        test_id = self.write_paper_fixture()
        catalog = self.provider.load_icar_catalog()
        self.assertEqual(catalog["tests"][0]["test_id"], test_id)

    def test_paper_and_matching_override_preserve_identity_and_answers(self):
        test_id = self.write_paper_fixture()
        paper = self.provider.load_icar_test(test_id)
        question = paper["questions"][0]
        self.assertEqual(question["id"], "Q1")
        self.assertEqual(question["options"], ["1", "2"])
        self.assertEqual(question["correct"], 0)
        self.assertEqual(question["explanation"], "Original explanation")
        self.assertEqual(question["list1"][0], {"label": "A", "text": "A1"})
        self.assertEqual(question["list2"][-1], {"label": "V", "text": "B5"})
        self.assertEqual(question["matching_rows"], [])

    def test_applying_override_does_not_mutate_source_file(self):
        test_id = self.write_paper_fixture()
        before = (self.data_dir / "paper.json").read_text(encoding="utf-8")
        self.provider.load_icar_test(test_id)
        after = (self.data_dir / "paper.json").read_text(encoding="utf-8")
        self.assertEqual(before, after)

    def test_non_icar_test_returns_none(self):
        self.assertIsNone(self.provider.load_icar_test("ordinary_test_1"))

    def test_catalog_rejects_path_traversal(self):
        self.write_json(self.data_dir / "catalog.json", {
            "tests": [{
                "test_id": "icar_phd_jrf_srf__bad",
                "file": "../outside.json",
                "question_count": 1,
            }]
        })
        with self.assertRaises(PremiumDataError):
            self.provider.load_icar_catalog()

    def test_paper_count_mismatch_fails_closed(self):
        test_id = self.write_paper_fixture()
        self.write_json(self.data_dir / "catalog.json", {
            "tests": [{"test_id": test_id, "file": "paper.json", "question_count": 2}]
        })
        with self.assertRaises(PremiumDataError):
            self.provider.load_icar_test(test_id)

    def test_seed_bundle_is_optional_but_validated_when_present(self):
        self.assertIsNone(self.provider.load_icar_seed_bundle())
        self.write_json(self.root / "data" / "icar_pyq_seed.json", {"datasets": []})
        self.assertEqual(self.provider.load_icar_seed_bundle(), {"datasets": []})

    def test_handbook_asset_is_read_without_modification(self):
        source = "window.handbookSeries = [];\n"
        (self.root / "miniapp_handbook_series.js").write_text(source, encoding="utf-8")
        self.assertEqual(self.provider.read_handbook_series_asset(), source)


    def test_repository_catalog_resolves_every_real_paper(self):
        provider = LocalPremiumDataProvider(Path(__file__).resolve().parents[1])
        catalog = provider.load_icar_catalog()
        self.assertEqual(len(catalog["tests"]), 15)
        seen_test_ids = set()
        for entry in catalog["tests"]:
            test_id = entry["test_id"]
            self.assertNotIn(test_id, seen_test_ids)
            seen_test_ids.add(test_id)
            paper = provider.load_icar_test(test_id)
            self.assertIsNotNone(paper, test_id)
            self.assertEqual(paper["test_id"], test_id)
            self.assertEqual(
                len(paper["questions"]),
                int(entry.get("question_count") or 120),
                test_id,
            )

    def test_jitendra_seed_payload_integrity_without_database_writes(self):
        from jitendra_series_seed import _load_records

        records, total_questions = _load_records()
        self.assertEqual(len(records), 8)
        self.assertEqual(total_questions, 600)
        self.assertEqual(
            [test_id for test_id, _ in records],
            [
                f"basic_horticulture_jitendra_singh_2026_set_{number:02d}"
                for number in range(1, 9)
            ],
        )


    def test_all_repository_papers_preserve_question_payloads(self):
        provider = LocalPremiumDataProvider(Path(__file__).resolve().parents[1])
        catalog = provider.load_icar_catalog()
        overrides = provider.load_matching_overrides()
        root = Path(__file__).resolve().parents[1]
        for entry in catalog["tests"]:
            test_id = entry["test_id"]
            raw_path = root / "data" / "icar_phd_jrf_srf" / entry["file"]
            raw = json.loads(raw_path.read_text(encoding="utf-8"))
            loaded = provider.load_icar_test(test_id)
            self.assertEqual(loaded["test_id"], raw["test_id"])
            self.assertEqual(len(loaded["questions"]), len(raw["questions"]))
            for original, actual in zip(raw["questions"], loaded["questions"]):
                for field in ("id", "source_question_id", "question", "options", "correct", "explanation"):
                    self.assertEqual(actual.get(field), original.get(field), f"{test_id}:{original.get('id')}:{field}")
            # Overrides are display-only: source files and source question records stay untouched.
            self.assertEqual(raw, json.loads(raw_path.read_text(encoding="utf-8")))
            paper_key = test_id.removeprefix("icar_phd_jrf_srf__")
            self.assertIsInstance(overrides.get(paper_key, {}), dict)

    def test_real_icar_seed_bundle_matches_declared_question_total(self):
        provider = LocalPremiumDataProvider(Path(__file__).resolve().parents[1])
        bundle = provider.load_icar_seed_bundle()
        self.assertIsNotNone(bundle)
        datasets = bundle["datasets"]
        actual_total = sum(
            len(dataset.get("questions", []))
            for dataset in datasets
            if isinstance(dataset, dict)
        )
        self.assertEqual(actual_total, bundle["total_questions"])
        self.assertEqual(actual_total, 1119)


if __name__ == "__main__":
    unittest.main()
