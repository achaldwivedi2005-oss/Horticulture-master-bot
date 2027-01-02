"""Tests that ICAR Ph.D. PYQ reads use the Supabase-backed mock_tests table."""
import ast
import json
import unittest
from pathlib import Path


BOT_SOURCE = Path(__file__).resolve().parents[1] / "bot.py"


class FakeResult:
    def __init__(self, rows):
        self.rows = rows

    def fetchall(self):
        return self.rows

    def fetchone(self):
        return self.rows[0] if self.rows else None


class FakeDatabase:
    def __init__(self, rows):
        self.rows = rows
        self.queries = []

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, sql, params=()):
        self.queries.append((sql, params))
        if "WHERE test_id LIKE ?" in sql:
            return FakeResult(self.rows)
        if "WHERE test_id=?" in sql:
            match = next((row for row in self.rows if row["test_id"] == params[0]), None)
            return FakeResult([match] if match else [])
        raise AssertionError("Unexpected SQL: " + sql)


def load_functions(database):
    tree = ast.parse(BOT_SOURCE.read_text(encoding="utf-8"))
    names = {"load_icar_pyq_catalog", "load_icar_pyq_static_test"}
    functions = [
        node for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name in names
    ]
    namespace = {
        "connect_database": lambda: database,
        "json": json,
        "load_icar_pyq_matching_overrides": lambda: {},
        "logger": type("Logger", (), {"warning": staticmethod(lambda *a, **k: None)})(),
    }
    module = ast.Module(body=functions, type_ignores=[])
    ast.fix_missing_locations(module)
    exec(compile(module, str(BOT_SOURCE), "exec"), namespace)
    return namespace


class IcarPyqSupabaseStorageTests(unittest.TestCase):
    def setUp(self):
        self.test = {
            "test_id": "icar_phd_jrf_srf__2024_fruit_science",
            "title": "ICAR Ph.D. JRF/SRF 2024 - Fruit Science",
            "subject": "Fruit Science",
            "year": 2024,
            "exam": "ICAR Ph.D. JRF/SRF",
            "duration_minutes": 120,
            "marking": {"correct": 4, "incorrect": 1},
            "access_tier": "premium",
            "prime_only": True,
            "question_formats": {"direct": 100, "matching": 20},
            "unscored_questions": [],
            "questions": [
                {"id": "Q1", "question": "Sample question?", "options": ["A", "B", "C", "D"], "correct": 0}
            ],
        }
        self.rows = [{
            "test_id": self.test["test_id"],
            "status": "published",
            "data": json.dumps(self.test),
        }]
        self.db = FakeDatabase(self.rows)
        self.functions = load_functions(self.db)

    def test_catalog_is_built_from_database_rows(self):
        catalog = self.functions["load_icar_pyq_catalog"]()
        self.assertEqual(catalog["total_papers"], 1)
        self.assertEqual(catalog["total_questions"], 1)
        self.assertEqual(catalog["subjects"], ["Fruit Science"])
        self.assertEqual(catalog["tests"][0]["test_id"], self.test["test_id"])
        self.assertEqual(catalog["tests"][0]["question_count"], 1)
        self.assertTrue(self.db.queries)

    def test_paper_is_read_from_database(self):
        paper = self.functions["load_icar_pyq_static_test"](self.test["test_id"])
        self.assertEqual(paper["title"], self.test["title"])
        self.assertEqual(paper["questions"][0]["id"], "Q1")
        self.assertEqual(paper["question_count"], 1)

    def test_matching_overrides_are_applied_to_response_without_mutating_database(self):
        original_data = self.rows[0]["data"]
        self.functions["load_icar_pyq_matching_overrides"] = lambda: {
            "2024_fruit_science": {
                "Q1": [
                    ["Arka", "Pusa", "Kashi", "Hisar"],
                    ["Mango", "Guava", "Banana", "Papaya"],
                ]
            }
        }
        paper = self.functions["load_icar_pyq_static_test"](self.test["test_id"])
        question = paper["questions"][0]
        self.assertEqual(question["list1"], [
            {"label": "A", "text": "Arka"},
            {"label": "B", "text": "Pusa"},
            {"label": "C", "text": "Kashi"},
            {"label": "D", "text": "Hisar"},
        ])
        self.assertEqual(question["list2"], [
            {"label": "I", "text": "Mango"},
            {"label": "II", "text": "Guava"},
            {"label": "III", "text": "Banana"},
            {"label": "IV", "text": "Papaya"},
        ])
        self.assertEqual(question["matching_rows"], [])
        self.assertEqual(self.rows[0]["data"], original_data)
        self.assertTrue(all(sql.lstrip().upper().startswith("SELECT") for sql, _ in self.db.queries))

    def test_non_icar_id_is_rejected_without_database_access(self):
        self.assertIsNone(self.functions["load_icar_pyq_static_test"]("other_test"))
        self.assertEqual(self.db.queries, [])


if __name__ == "__main__":
    unittest.main()
