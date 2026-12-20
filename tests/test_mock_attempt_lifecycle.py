"""Isolated integration tests for Mini App mock-attempt lifecycle.

The real MiniAppHandler.do_POST method is compiled from bot.py, but the test
harness supplies a temporary SQLite database and a fake authenticated user.
No Telegram network calls, production credentials, or production database are
used. This exercises the actual start -> answer -> submit route code.
"""
import ast
import datetime
import io
import json
import random
import sqlite3
import tempfile
import time
import unittest
from unittest.mock import patch
import uuid
from pathlib import Path
from urllib.parse import urlparse


BOT_SOURCE = Path(__file__).resolve().parents[1] / "bot.py"


class NullLogger:
    def exception(self, *args, **kwargs):
        pass

    def warning(self, *args, **kwargs):
        pass

    def info(self, *args, **kwargs):
        pass


def extract_do_post():
    tree = ast.parse(BOT_SOURCE.read_text(encoding="utf-8"))
    handler = next(
        node for node in tree.body
        if isinstance(node, ast.ClassDef) and node.name == "MiniAppHandler"
    )
    method = next(
        node for node in handler.body
        if isinstance(node, ast.FunctionDef) and node.name == "do_POST"
    )
    module = ast.Module(body=[method], type_ignores=[])
    ast.fix_missing_locations(module)
    namespace = {
        "datetime": datetime,
        "json": json,
        "logger": NullLogger(),
        "load_icar_pyq_static_test": lambda test_id: None,
        "needs_save": False,
        "random": random,
        "time": time,
        "urlparse": urlparse,
        "users_data": {},
        "uuid": uuid,
    }
    exec(compile(module, str(BOT_SOURCE), "exec"), namespace)
    return namespace["do_POST"], namespace


DO_POST, HANDLER_GLOBALS = extract_do_post()


class DatabaseHarness:
    def __init__(self, path):
        self.path = path
        self.connections = []

    def connect(self):
        connection = sqlite3.connect(self.path, timeout=5)
        connection.row_factory = sqlite3.Row
        self.connections.append(connection)
        return connection

    def close(self):
        for connection in self.connections:
            try:
                connection.close()
            except sqlite3.Error:
                pass


class MiniAppRequestHarness:
    do_POST = DO_POST

    def __init__(self, database, path, payload):
        self.db = database
        self.path = path
        raw = json.dumps(payload).encode("utf-8")
        self.headers = {"Content-Length": str(len(raw))}
        self.rfile = io.BytesIO(raw)
        self.user = {"id": "424242", "first_name": "Regression Test"}
        self.response = None

    def _user(self):
        # Represents a successfully validated Telegram WebApp identity.
        return self.user

    def _body(self):
        size = int(self.headers.get("Content-Length", "0"))
        if size < 0 or size > 7 * 1024 * 1024:
            raise ValueError("request_too_large")
        return json.loads(self.rfile.read(size) or b"{}")

    def _db(self):
        return self.db.connect()

    def _json(self, status, value):
        self.response = (status, value)

    def _is_admin(self, user):
        return False

    def _with_question_photo_urls(self, questions, uid):
        return questions

    def _record_study(self, uid, user, points=0, played=0):
        # Keep profile/study tracking outside this attempt-lifecycle test.
        return None


class MockAttemptLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.temp_dir.name) / "mock-attempts.sqlite3")
        self.database = DatabaseHarness(self.db_path)
        with sqlite3.connect(self.db_path) as db:
            db.executescript(
                """
                CREATE TABLE mock_tests (
                    test_id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    starts_at TEXT,
                    data TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE miniapp_prime_members (
                    uid TEXT PRIMARY KEY,
                    starts_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'active'
                );
                CREATE TABLE mock_attempts (
                    attempt_id TEXT PRIMARY KEY,
                    test_id TEXT NOT NULL,
                    uid TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    deadline_at TEXT NOT NULL,
                    submitted_at TEXT,
                    status TEXT NOT NULL,
                    answers_json TEXT NOT NULL,
                    result_json TEXT
                );
                CREATE TABLE mock_error_bank (
                    error_id TEXT PRIMARY KEY,
                    uid TEXT NOT NULL,
                    test_id TEXT NOT NULL,
                    attempt_id TEXT NOT NULL,
                    question_id TEXT NOT NULL,
                    question_json TEXT NOT NULL,
                    user_answer TEXT,
                    correct_answer TEXT,
                    created_at TEXT NOT NULL
                );
                """
            )
        self.original_static_loader = HANDLER_GLOBALS["load_icar_pyq_static_test"]

    def tearDown(self):
        HANDLER_GLOBALS["load_icar_pyq_static_test"] = self.original_static_loader
        self.database.close()
        self.temp_dir.cleanup()

    def sample_test(self, title):
        return {
            "title": title,
            "test_type": "test_series",
            "is_handbook_series": True,
            "access_tier": "public",
            "duration_minutes": 5,
            "marking": {"correct": 4, "incorrect": 1},
            "questions": [
                {
                    "id": "q-001",
                    "question": "Which option is correct?",
                    "options": ["Incorrect", "Correct"],
                    "correct": 1,
                    "explanation": "The second option is correct.",
                },
                {
                    "id": "q-002",
                    "question": "Which statement is correct?",
                    "options": ["Incorrect", "Correct"],
                    "correct": 1,
                    "explanation": "The second option is also correct.",
                }
            ],
        }

    def request(self, path, payload):
        handler = MiniAppRequestHarness(self.database, path, payload)
        handler.do_POST()
        self.assertIsNotNone(handler.response, f"No response returned for {path}")
        return handler.response

    def run_attempt(self, test_id, question_count=1, shuffle_questions=False):
        status, started = self.request(
            "/api/mock/start",
            {
                "test_id": test_id,
                "mode": "exam",
                "question_count": question_count,
                "duration_minutes": 5,
                "shuffle_questions": shuffle_questions,
            },
        )
        self.assertEqual(status, 201, started)
        self.assertEqual(started["question_count"], question_count)
        self.assertEqual(len(started["questions"]), question_count)
        # Correct answers and explanations must not leak in the exam payload.
        for question in started["questions"]:
            self.assertNotIn("correct", question)
            self.assertNotIn("explanation", question)

        attempt_id = started["attempt_id"]
        selected_question_id = started["questions"][0]["id"]
        answer_time = int(time.time())
        with patch("time.time", return_value=answer_time):
            answer_status, answer_result = self.request(
                "/api/mock/answer",
                {"attempt_id": attempt_id, "question_id": selected_question_id, "answer": 1},
            )
        self.assertEqual(answer_status, 200, answer_result)
        self.assertTrue(answer_result["saved"])
        self.assertTrue(answer_result["correct"])
        self.assertNotIn("correct_answer", answer_result)
        self.assertNotIn("explanation", answer_result)

        with patch("time.time", return_value=answer_time + 4):
            early_status, early_feedback = self.request(
                "/api/mock/feedback",
                {"attempt_id": attempt_id, "question_id": selected_question_id},
            )
        self.assertEqual(early_status, 425, early_feedback)
        with patch("time.time", return_value=answer_time + 5):
            feedback_status, feedback = self.request(
                "/api/mock/feedback",
                {"attempt_id": attempt_id, "question_id": selected_question_id},
            )
        self.assertEqual(feedback_status, 200, feedback)
        self.assertTrue(feedback["ready"])
        self.assertEqual(feedback["correct_answer"], "B")
        self.assertIn("explanation", feedback)

        duplicate_status, duplicate = self.request(
            "/api/mock/answer",
            {"attempt_id": attempt_id, "question_id": selected_question_id, "answer": 1},
        )
        self.assertEqual(duplicate_status, 409, duplicate)

        submit_status, submitted = self.request(
            "/api/mock/submit",
            {"attempt_id": attempt_id},
        )
        self.assertEqual(submit_status, 200, submitted)
        result = submitted["result"]
        self.assertEqual(result["total"], question_count)
        self.assertEqual(result["attempted"], 1)
        self.assertEqual(result["correct"], 1)
        self.assertEqual(result["incorrect"], 0)
        self.assertEqual(result["unattempted"], question_count - 1)
        self.assertEqual(result["score"], 4)
        self.assertEqual(result["maximum"], question_count * 4)
        self.assertEqual(result["percentage"], 100 / question_count)
        self.assertTrue(result["answer_review"][0]["is_correct"])
        self.assertEqual(
            result["answer_review"][0]["explanation"],
            "The second option is correct." if selected_question_id == "q-001" else "The second option is also correct.",
        )

        with self.database.connect() as db:
            row = db.execute(
                "SELECT status, answers_json, result_json FROM mock_attempts WHERE attempt_id=?",
                (attempt_id,),
            ).fetchone()
        self.assertEqual(row["status"], "submitted")
        self.assertEqual(json.loads(row["answers_json"])[selected_question_id], 1)
        self.assertEqual(json.loads(row["result_json"])["correct"], 1)

    def test_database_backed_test_series_start_answer_submit(self):
        test_id = "db-test-series-001"
        payload = self.sample_test("Database Test Series")
        with sqlite3.connect(self.db_path) as db:
            db.execute(
                "INSERT INTO mock_tests(test_id,status,starts_at,data,created_at,updated_at) "
                "VALUES(?,?,?,?,?,?)",
                (
                    test_id,
                    "published",
                    None,
                    json.dumps(payload),
                    str(int(time.time())),
                    str(int(time.time())),
                ),
            )
        self.run_attempt(test_id, question_count=2)

    def test_database_backed_subset_start_answer_submit(self):
        test_id = "db-test-series-subset-001"
        payload = self.sample_test("Database Test Series Subset")
        with sqlite3.connect(self.db_path) as db:
            db.execute(
                "INSERT INTO mock_tests(test_id,status,starts_at,data,created_at,updated_at) "
                "VALUES(?,?,?,?,?,?)",
                (
                    test_id,
                    "published",
                    None,
                    json.dumps(payload),
                    str(int(time.time())),
                    str(int(time.time())),
                ),
            )
        self.run_attempt(test_id, question_count=1, shuffle_questions=False)

    def test_database_backed_shuffled_subset_start_answer_submit(self):
        test_id = "db-test-series-shuffled-subset-001"
        payload = self.sample_test("Database Test Series Shuffled Subset")
        with sqlite3.connect(self.db_path) as db:
            db.execute(
                "INSERT INTO mock_tests(test_id,status,starts_at,data,created_at,updated_at) "
                "VALUES(?,?,?,?,?,?)",
                (
                    test_id,
                    "published",
                    None,
                    json.dumps(payload),
                    str(int(time.time())),
                    str(int(time.time())),
                ),
            )
        self.run_attempt(test_id, question_count=1, shuffle_questions=True)

    def test_static_icar_test_start_answer_submit(self):
        test_id = "icar-static-regression-001"
        static_payload = self.sample_test("Static ICAR PYQ")
        HANDLER_GLOBALS["load_icar_pyq_static_test"] = (
            lambda requested_id: static_payload if requested_id == test_id else None
        )
        # No mock_tests row is inserted: this forces the static-ICAR fallback.
        self.run_attempt(test_id)


if __name__ == "__main__":
    unittest.main()
