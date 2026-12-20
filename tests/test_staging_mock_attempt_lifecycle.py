"""Isolated integration tests for the staging Mini App Test Series lifecycle.

These tests execute the real MiniAppHandler.do_POST method extracted from
bot.py, while using temporary SQLite tables and a fake authenticated identity.
No Telegram credentials, network calls, or live databases are used.
"""
import ast
import io
import json
import random
import sqlite3
import tempfile
import time
import unittest
import urllib
import uuid
from pathlib import Path
from threading import Barrier, Lock, Thread
from urllib.parse import urlparse

from mock_attempt_engine import (
    evaluate_answer,
    grade_attempt,
    prepare_attempt,
    public_question,
)


BOT_SOURCE = Path(__file__).resolve().parents[1] / "bot.py"
_VALIDATION_CACHE = {}
_VALIDATION_LOCK = Lock()


class NullLogger:
    def exception(self, *args, **kwargs):
        pass

    def warning(self, *args, **kwargs):
        pass

    def info(self, *args, **kwargs):
        pass


def cache_attempt_questions(attempt_id, questions, deadline):
    valid_ids = {}
    for index, question in enumerate(questions or []):
        if not isinstance(question, dict):
            continue
        question_id = str(question.get("id", question.get("question_id", index)))
        options = question.get("options", [])
        valid_ids[question_id] = len(options) if isinstance(options, list) else 0
    with _VALIDATION_LOCK:
        _VALIDATION_CACHE[attempt_id] = (int(deadline), valid_ids)


def get_attempt_question_options(attempt_id):
    now = int(time.time())
    with _VALIDATION_LOCK:
        cached = _VALIDATION_CACHE.get(attempt_id)
        if not cached:
            return None
        if cached[0] <= now:
            _VALIDATION_CACHE.pop(attempt_id, None)
            return None
        return cached[1]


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
        "_cache_mock_attempt_questions": cache_attempt_questions,
        "_get_mock_attempt_question_options": get_attempt_question_options,
        "datetime": __import__("datetime"),
        "evaluate_answer": evaluate_answer,
        "grade_attempt": grade_attempt,
        "json": json,
        "logger": NullLogger(),
        "needs_save": False,
        "prepare_attempt": prepare_attempt,
        "public_question": public_question,
        "random": random,
        "time": time,
        "urlparse": urlparse,
        "users_data": {},
        "uuid": uuid,
    }
    exec(compile(module, str(BOT_SOURCE), "exec"), namespace)
    return namespace["do_POST"]


def extract_do_get():
    tree = ast.parse(BOT_SOURCE.read_text(encoding="utf-8"))
    handler = next(
        node for node in tree.body
        if isinstance(node, ast.ClassDef) and node.name == "MiniAppHandler"
    )
    method = next(
        node for node in handler.body
        if isinstance(node, ast.FunctionDef) and node.name == "do_GET"
    )
    module = ast.Module(body=[method], type_ignores=[])
    ast.fix_missing_locations(module)
    namespace = {
        "os": __import__("os"),
        "evaluate_answer": evaluate_answer,
        "grade_attempt": grade_attempt,
        "json": json,
        "public_question": public_question,
        "time": time,
        "urllib": urllib,
        "urlparse": urlparse,
    }
    exec(compile(module, str(BOT_SOURCE), "exec"), namespace)
    return namespace["do_GET"]

DO_POST = extract_do_post()
DO_GET = extract_do_get()


class DatabaseHarness:
    def __init__(self, path):
        self.path = path
        self.connections = []
        self.study_events = []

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
    do_GET = DO_GET

    def __init__(self, database, path, payload, user_id="424242"):
        self.db = database
        self.path = path
        raw = json.dumps(payload).encode("utf-8")
        self.headers = {"Content-Length": str(len(raw))}
        self.rfile = io.BytesIO(raw)
        self.user = {"id": str(user_id), "first_name": "Staging Regression Test"}
        self.response = None

    def _user(self):
        # Represents successfully validated Telegram WebApp initData.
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

    def _discussion_prime(self, uid):
        # Attempt-lifecycle tests exercise a signed-in Prime learner.
        # Access control itself is verified by the dedicated API tests.
        return True

    def _decorate_question(self, question):
        return question

    def _record_study(self, uid, user, points=0, played=0):
        # Track calls so retry/concurrency tests can prove study credit is once-only.
        self.db.study_events.append({
            "uid": str(uid), "points": int(points), "played": int(played)
        })
        return None


class StagingMockAttemptLifecycleTests(unittest.TestCase):
    def setUp(self):
        _VALIDATION_CACHE.clear()
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.temp_dir.name) / "staging-attempts.sqlite3")
        self.database = DatabaseHarness(self.db_path)
        with sqlite3.connect(self.db_path) as db:
            db.executescript(
                """
                CREATE TABLE mock_tests (
                    test_id TEXT PRIMARY KEY,
                    status TEXT NOT NULL DEFAULT 'draft',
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
                CREATE TABLE mock_attempt_configs (
                    attempt_id TEXT PRIMARY KEY,
                    config_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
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

    def tearDown(self):
        self.database.close()
        self.temp_dir.cleanup()
        _VALIDATION_CACHE.clear()

    def sample_test(self, title="Staging Test Series"):
        questions = []
        for number in range(1, 5):
            questions.append({
                "id": f"q-{number:03d}",
                "question": f"Which option is correct for question {number}?",
                "options": [f"Incorrect {number}", f"Correct {number}"],
                "correct": 1,
                "answer": 1,
                "answer_key": 1,
                "correct_answer": f"Correct {number}",
                "correct_index": 1,
                "correct_indices": [1],
                "explanation": f"Explanation for question {number}.",
                "source_answer_note": f"Private source note {number}.",
                "book_reference": "Staging test reference",
                "page_reference": "Page 12",
            })
        return {
            "title": title,
            "test_type": "test_series",
            "access_tier": "public",
            "is_locked": False,
            "duration_minutes": 5,
            "marking": {"correct": 4, "incorrect": 1},
            "questions": questions,
        }

    def register_test(self, test_id, payload=None):
        payload = payload or self.sample_test()
        now = str(int(time.time()))
        with sqlite3.connect(self.db_path) as db:
            db.execute(
                "INSERT INTO mock_tests(test_id,status,starts_at,data,created_at,updated_at) "
                "VALUES(?,?,?,?,?,?)",
                (test_id, "published", None, json.dumps(payload), now, now),
            )

    def request(self, path, payload, user_id="424242"):
        handler = MiniAppRequestHarness(self.database, path, payload, user_id=user_id)
        handler.do_POST()
        self.assertIsNotNone(handler.response, f"No response returned for {path}")
        return handler.response

    def get_request(self, path, user_id="424242"):
        handler = MiniAppRequestHarness(
            self.database, path, {}, user_id=user_id
        )
        handler.do_GET()
        self.assertIsNotNone(handler.response, f"No response returned for {path}")
        return handler.response

    def start_attempt(self, test_id, question_count="all", mode="exam",
                      shuffle_questions=False, shuffle_options=False):
        status, response = self.request(
            "/api/mock/start",
            {
                "test_id": test_id,
                "mode": mode,
                "question_count": question_count,
                "duration_minutes": 5,
                "shuffle_questions": shuffle_questions,
                "shuffle_options": shuffle_options,
            },
        )
        self.assertEqual(status, 201, response)
        self.assertEqual(len(response["questions"]), response["question_count"])
        config_row = None
        with self.database.connect() as db:
            config_row = db.execute(
                "SELECT config_json FROM mock_attempt_configs WHERE attempt_id=?",
                (response["attempt_id"],),
            ).fetchone()
        self.assertIsNotNone(config_row)
        config = json.loads(config_row["config_json"])
        return response, config

    def answer_and_submit(self, started, config, mode="exam"):
        # Verify the public start payload never includes answer-bearing fields.
        for question in started["questions"]:
            for private_field in (
                "correct", "answer", "answer_key", "correct_answer",
                "correct_index", "correct_indices", "explanation",
                "source_answer_note",
            ):
                self.assertNotIn(private_field, question, private_field)

        first_public_question = started["questions"][0]
        question_id = str(first_public_question["id"])
        private_question = next(
            q for q in config["questions"] if str(q["id"]) == question_id
        )
        correct_option = private_question["correct"]

        answer_status, answer_response = self.request(
            "/api/mock/answer",
            {
                "attempt_id": started["attempt_id"],
                "question_id": question_id,
                "answer": correct_option,
            },
        )
        self.assertEqual(answer_status, 200, answer_response)
        self.assertTrue(answer_response["saved"])

        if mode == "practice":
            self.assertTrue(answer_response["correct"])
            self.assertIn("Explanation for question", answer_response["explanation"])
            self.assertIn("Private source note", answer_response["source_answer_note"])
            self.assertIn("Correct", answer_response["correct_answer"])

        submit_status, submitted = self.request(
            "/api/mock/submit",
            {"attempt_id": started["attempt_id"]},
        )
        self.assertEqual(submit_status, 200, submitted)
        result = submitted["result"]
        self.assertEqual(result["total"], len(config["questions"]))
        self.assertEqual(result["attempted"], 1)
        self.assertEqual(result["correct"], 1)
        self.assertEqual(result["incorrect"], 0)
        self.assertEqual(result["unattempted"], len(config["questions"]) - 1)
        self.assertEqual(result["score"], 4)
        self.assertEqual(result["maximum"], len(config["questions"]) * 4)
        self.assertAlmostEqual(result["percentage"], 100 / len(config["questions"]))

        review = submitted["answer_review"]
        reviewed = next(item for item in review if item["id"] == question_id)
        self.assertTrue(reviewed["is_correct"])
        self.assertIn("Explanation for question", reviewed["explanation"])
        self.assertIn("Private source note", reviewed["source_answer_note"])

        with self.database.connect() as db:
            row = db.execute(
                "SELECT status, answers_json, result_json FROM mock_attempts "
                "WHERE attempt_id=?",
                (started["attempt_id"],),
            ).fetchone()
        self.assertEqual(row["status"], "submitted")
        self.assertEqual(json.loads(row["answers_json"])[question_id], correct_option)
        self.assertEqual(json.loads(row["result_json"])["correct"], 1)

    def test_full_database_test_series_start_answer_submit(self):
        test_id = "staging-full-series"
        self.register_test(test_id)
        started, config = self.start_attempt(test_id)
        self.assertEqual(started["question_count"], 4)
        self.answer_and_submit(started, config)

    def test_database_test_series_subset_start_answer_submit(self):
        test_id = "staging-subset-series"
        self.register_test(test_id)
        started, config = self.start_attempt(test_id, question_count=2)
        self.assertEqual(started["question_count"], 2)
        self.assertEqual(len({q["id"] for q in config["questions"]}), 2)
        self.answer_and_submit(started, config)

    def test_shuffled_question_and_option_subset_start_answer_submit(self):
        test_id = "staging-shuffled-series"
        self.register_test(test_id)
        started, config = self.start_attempt(
            test_id,
            question_count=3,
            shuffle_questions=True,
            shuffle_options=True,
        )
        self.assertEqual(started["question_count"], 3)
        self.assertEqual(len({q["id"] for q in config["questions"]}), 3)
        self.answer_and_submit(started, config)

    def test_practice_mode_reveals_feedback_only_after_answer(self):
        test_id = "staging-practice-series"
        self.register_test(test_id)
        started, config = self.start_attempt(test_id, question_count=1, mode="practice")
        self.answer_and_submit(started, config, mode="practice")

    def test_invalid_question_count_creates_no_attempt(self):
        test_id = "staging-invalid-count"
        self.register_test(test_id)
        status, response = self.request(
            "/api/mock/start",
            {"test_id": test_id, "question_count": 999, "mode": "exam"},
        )
        self.assertEqual(status, 400, response)
        self.assertEqual(response["error"], "invalid_test_settings")
        with self.database.connect() as db:
            count = db.execute("SELECT COUNT(*) FROM mock_attempts").fetchone()[0]
        self.assertEqual(count, 0)


    def test_attempt_is_private_to_the_starting_telegram_user(self):
        test_id = "staging-owner-isolation"
        self.register_test(test_id)
        started, config = self.start_attempt(test_id)
        attempt_id = started["attempt_id"]
        question_id = str(config["questions"][0]["id"])

        other_status, other_answer = self.request(
            "/api/mock/answer",
            {"attempt_id": attempt_id, "question_id": question_id, "answer": 1},
            user_id="987654",
        )
        self.assertEqual(other_status, 404, other_answer)
        other_submit_status, other_submit = self.request(
            "/api/mock/submit",
            {"attempt_id": attempt_id},
            user_id="987654",
        )
        self.assertEqual(other_submit_status, 404, other_submit)

        with self.database.connect() as db:
            row = db.execute(
                "SELECT uid, status, answers_json FROM mock_attempts WHERE attempt_id=?",
                (attempt_id,),
            ).fetchone()
        self.assertEqual(row["uid"], "424242")
        self.assertEqual(row["status"], "running")
        self.assertEqual(json.loads(row["answers_json"]), {})

        owner_status, owner_result = self.request(
            "/api/mock/submit", {"attempt_id": attempt_id}
        )
        self.assertEqual(owner_status, 200, owner_result)
        self.assertEqual(owner_result["result"]["unattempted"], len(config["questions"]))

    def test_invalid_question_and_answer_options_are_rejected_without_saving(self):
        test_id = "staging-invalid-answer"
        self.register_test(test_id)
        started, config = self.start_attempt(test_id)
        attempt_id = started["attempt_id"]
        valid_question_id = str(config["questions"][0]["id"])

        cases = (
            ({"question_id": "not-in-this-attempt", "answer": 0}, "invalid_answer"),
            ({"question_id": valid_question_id, "answer": 99}, "invalid_answer_option"),
            ({"question_id": valid_question_id, "answer": True}, "invalid_answer_option"),
        )
        for values, error in cases:
            status, response = self.request(
                "/api/mock/answer", {"attempt_id": attempt_id, **values}
            )
            self.assertEqual(status, 400, response)
            self.assertEqual(response["error"], error)

        with self.database.connect() as db:
            row = db.execute(
                "SELECT answers_json, status FROM mock_attempts WHERE attempt_id=?",
                (attempt_id,),
            ).fetchone()
        self.assertEqual(json.loads(row["answers_json"]), {})
        self.assertEqual(row["status"], "running")

    def test_answer_validation_recovers_from_saved_snapshot_after_cache_loss(self):
        test_id = "staging-cache-recovery"
        self.register_test(test_id)
        started, config = self.start_attempt(test_id)
        question_id = str(config["questions"][0]["id"])
        correct_option = config["questions"][0]["correct"]

        # Simulate a process restart: in-memory validation cache is gone,
        # but the durable attempt configuration remains in SQLite.
        _VALIDATION_CACHE.clear()
        answer_status, answer_response = self.request(
            "/api/mock/answer",
            {
                "attempt_id": started["attempt_id"],
                "question_id": question_id,
                "answer": correct_option,
            },
        )
        self.assertEqual(answer_status, 200, answer_response)
        self.assertTrue(answer_response["saved"])
        self.assertIn(started["attempt_id"], _VALIDATION_CACHE)

        submit_status, submitted = self.request(
            "/api/mock/submit", {"attempt_id": started["attempt_id"]}
        )
        self.assertEqual(submit_status, 200, submitted)
        self.assertEqual(submitted["result"]["correct"], 1)
        self.assertEqual(submitted["result"]["attempted"], 1)



    def test_practice_mode_blank_answers_do_not_reveal_feedback_or_count_as_attempted(self):
        test_id = "staging-practice-blank-answer"
        self.register_test(test_id)
        started, config = self.start_attempt(test_id, question_count=1, mode="practice")
        question_id = str(config["questions"][0]["id"])

        for blank_answer in (None, []):
            status, response = self.request(
                "/api/mock/answer",
                {
                    "attempt_id": started["attempt_id"],
                    "question_id": question_id,
                    "answer": blank_answer,
                },
            )
            self.assertEqual(status, 200, response)
            self.assertTrue(response["saved"])
            for private_field in (
                "correct", "correct_index", "correct_indices", "correct_answer",
                "explanation", "source_answer_note",
            ):
                self.assertNotIn(private_field, response, private_field)

        submit_status, submitted = self.request(
            "/api/mock/submit", {"attempt_id": started["attempt_id"]}
        )
        self.assertEqual(submit_status, 200, submitted)
        self.assertEqual(submitted["result"]["attempted"], 0)
        self.assertEqual(submitted["result"]["correct"], 0)
        self.assertEqual(submitted["result"]["incorrect"], 0)
        self.assertEqual(submitted["result"]["unattempted"], 1)



    def test_legacy_full_mock_hides_answer_notes_and_treats_empty_arrays_as_unanswered(self):
        test_id = "staging-legacy-full-mock-privacy"
        payload = self.sample_test()
        payload["test_type"] = "full_mock"
        self.register_test(test_id, payload)

        status, started = self.request(
            "/api/mock/start",
            {"test_id": test_id, "mode": "exam"},
        )
        self.assertEqual(status, 201, started)
        self.assertEqual(started["question_count"] if "question_count" in started else 4, 4)
        private_fields = (
            "correct", "answer", "answer_key", "correct_answer",
            "correct_index", "correct_indices", "explanation",
            "source_answer_note",
        )
        for question in started["questions"]:
            for field in private_fields:
                self.assertNotIn(field, question, field)

        question_id = str(started["questions"][0]["id"])
        for blank_answer in (None, []):
            answer_status, answer_response = self.request(
                "/api/mock/answer",
                {
                    "attempt_id": started["attempt_id"],
                    "question_id": question_id,
                    "answer": blank_answer,
                },
            )
            self.assertEqual(answer_status, 200, answer_response)

        submit_status, submitted = self.request(
            "/api/mock/submit",
            {"attempt_id": started["attempt_id"]},
        )
        self.assertEqual(submit_status, 200, submitted)
        self.assertEqual(submitted["result"]["attempted"], 0)
        self.assertEqual(submitted["result"]["correct"], 0)
        self.assertEqual(submitted["result"]["incorrect"], 0)
        self.assertEqual(submitted["result"]["unattempted"], 4)



    def test_submit_is_idempotent_and_awards_study_credit_once(self):
        test_id = "staging-idempotent-submit"
        self.register_test(test_id)
        started, config = self.start_attempt(test_id, question_count=1)
        question = config["questions"][0]
        answer_status, saved = self.request(
            "/api/mock/answer",
            {
                "attempt_id": started["attempt_id"],
                "question_id": str(question["id"]),
                "answer": question["correct"],
            },
        )
        self.assertEqual(answer_status, 200, saved)

        first_status, first = self.request(
            "/api/mock/submit", {"attempt_id": started["attempt_id"]}
        )
        second_status, second = self.request(
            "/api/mock/submit", {"attempt_id": started["attempt_id"]}
        )
        self.assertEqual(first_status, 200, first)
        self.assertEqual(second_status, 200, second)
        self.assertTrue(second["already_submitted"])
        self.assertEqual(second["result"], first["result"])
        self.assertEqual(len(second["answer_review"]), 1)
        self.assertEqual(len(self.database.study_events), 1)
        self.assertEqual(self.database.study_events[0]["played"], 1)

        with self.database.connect() as db:
            row = db.execute(
                "SELECT status, result_json FROM mock_attempts WHERE attempt_id=?",
                (started["attempt_id"],),
            ).fetchone()
        self.assertEqual(row["status"], "submitted")
        self.assertEqual(json.loads(row["result_json"]), first["result"])

    def test_concurrent_submit_requests_are_retry_safe(self):
        test_id = "staging-concurrent-submit"
        self.register_test(test_id)
        started, config = self.start_attempt(test_id, question_count=1)
        attempt_id = started["attempt_id"]
        barrier = Barrier(2)
        handlers = [
            MiniAppRequestHarness(
                self.database, "/api/mock/submit", {"attempt_id": attempt_id}
            )
            for _ in range(2)
        ]
        failures = []

        def submit(handler):
            try:
                barrier.wait(timeout=5)
                handler.do_POST()
            except Exception as exc:
                failures.append(exc)

        threads = [Thread(target=submit, args=(handler,)) for handler in handlers]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10)

        self.assertFalse(any(thread.is_alive() for thread in threads))
        self.assertEqual(failures, [])
        responses = [handler.response for handler in handlers]
        self.assertTrue(all(response and response[0] == 200 for response in responses), responses)
        bodies = [response[1] for response in responses]
        self.assertEqual(sum(bool(body.get("already_submitted")) for body in bodies), 1)
        self.assertEqual(len(self.database.study_events), 1)

        with self.database.connect() as db:
            row = db.execute(
                "SELECT status FROM mock_attempts WHERE attempt_id=?",
                (attempt_id,),
            ).fetchone()
        self.assertEqual(row["status"], "submitted")

    def test_answer_cannot_change_after_attempt_is_submitted(self):
        test_id = "staging-answer-after-submit"
        self.register_test(test_id)
        started, config = self.start_attempt(test_id, question_count=1)
        attempt_id = started["attempt_id"]
        question = config["questions"][0]
        answer_status, answer = self.request(
            "/api/mock/answer",
            {
                "attempt_id": attempt_id,
                "question_id": str(question["id"]),
                "answer": question["correct"],
            },
        )
        self.assertEqual(answer_status, 200, answer)
        submit_status, submitted = self.request(
            "/api/mock/submit", {"attempt_id": attempt_id}
        )
        self.assertEqual(submit_status, 200, submitted)

        late_status, late = self.request(
            "/api/mock/answer",
            {
                "attempt_id": attempt_id,
                "question_id": str(question["id"]),
                "answer": 0,
            },
        )
        self.assertEqual(late_status, 404, late)
        self.assertEqual(len(self.database.study_events), 1)

        with self.database.connect() as db:
            row = db.execute(
                "SELECT status, answers_json FROM mock_attempts WHERE attempt_id=?",
                (attempt_id,),
            ).fetchone()
        self.assertEqual(row["status"], "submitted")
        self.assertEqual(json.loads(row["answers_json"])[str(question["id"])], question["correct"])



    def test_expired_answer_request_submits_only_previously_saved_answers(self):
        test_id = "staging-expired-answer-autosubmit"
        self.register_test(test_id)
        started, config = self.start_attempt(test_id, question_count=2)
        attempt_id = started["attempt_id"]
        first, second = config["questions"]

        save_status, saved = self.request(
            "/api/mock/answer",
            {
                "attempt_id": attempt_id,
                "question_id": str(first["id"]),
                "answer": first["correct"],
            },
        )
        self.assertEqual(save_status, 200, saved)

        with self.database.connect() as db:
            db.execute(
                "UPDATE mock_attempts SET deadline_at=? WHERE attempt_id=?",
                (str(int(time.time()) - 1), attempt_id),
            )

        late_status, auto_submitted = self.request(
            "/api/mock/answer",
            {
                "attempt_id": attempt_id,
                "question_id": str(second["id"]),
                "answer": 0 if second["correct"] != 0 else 1,
            },
        )
        self.assertEqual(late_status, 200, auto_submitted)
        self.assertEqual(auto_submitted["result"]["attempted"], 1)
        self.assertEqual(auto_submitted["result"]["correct"], 1)
        self.assertEqual(auto_submitted["result"]["unattempted"], 1)
        self.assertEqual(len(self.database.study_events), 1)

        retry_status, retry = self.request(
            "/api/mock/submit", {"attempt_id": attempt_id}
        )
        self.assertEqual(retry_status, 200, retry)
        self.assertTrue(retry["already_submitted"])
        self.assertEqual(retry["result"], auto_submitted["result"])
        with self.database.connect() as db:
            row = db.execute(
                "SELECT status, answers_json FROM mock_attempts WHERE attempt_id=?",
                (attempt_id,),
            ).fetchone()
        answers = json.loads(row["answers_json"])
        self.assertEqual(row["status"], "submitted")
        self.assertEqual(answers, {str(first["id"]): first["correct"]})




    def test_resume_restores_saved_answers_and_practice_feedback_safely(self):
        test_id = "staging-resume-practice"
        self.register_test(test_id)
        started, config = self.start_attempt(
            test_id, question_count=2, mode="practice",
            shuffle_questions=True, shuffle_options=True,
        )
        attempt_id = started["attempt_id"]
        first, second = config["questions"]
        first_status, first_feedback = self.request(
            "/api/mock/answer",
            {"attempt_id": attempt_id, "question_id": str(first["id"]), "answer": first["correct"]},
        )
        second_wrong = 0 if second["correct"] != 0 else 1
        second_status, second_feedback = self.request(
            "/api/mock/answer",
            {"attempt_id": attempt_id, "question_id": str(second["id"]), "answer": second_wrong},
        )
        self.assertEqual(first_status, 200, first_feedback)
        self.assertEqual(second_status, 200, second_feedback)
        status, resumed = self.get_request(f"/api/mock/resume?attempt_id={attempt_id}")
        self.assertEqual(status, 200, resumed)
        self.assertEqual(resumed["status"], "running")
        self.assertEqual(resumed["attempt_id"], attempt_id)
        self.assertEqual(resumed["test_id"], test_id)
        self.assertEqual(resumed["mode"], "practice")
        self.assertEqual(resumed["question_count"], 2)
        self.assertTrue(resumed["shuffle_questions"])
        self.assertTrue(resumed["shuffle_options"])
        self.assertEqual(resumed["answers"], {str(first["id"]): first["correct"], str(second["id"]): second_wrong})
        self.assertEqual(set(resumed["feedback"]), {str(first["id"]), str(second["id"])})
        self.assertTrue(resumed["feedback"][str(first["id"])]["correct"])
        self.assertFalse(resumed["feedback"][str(second["id"])]["correct"])
        for question in resumed["questions"]:
            for private_field in (
                "correct", "answer", "answer_key", "correct_answer",
                "correct_index", "correct_indices", "explanation",
                "source_answer_note",
            ):
                self.assertNotIn(private_field, question)

    def test_resume_is_private_and_submitted_result_can_be_recovered(self):
        test_id = "staging-resume-submitted"
        self.register_test(test_id)
        started, config = self.start_attempt(test_id, question_count=1)
        attempt_id = started["attempt_id"]
        question = config["questions"][0]
        answer_status, saved = self.request(
            "/api/mock/answer",
            {"attempt_id": attempt_id, "question_id": str(question["id"]), "answer": question["correct"]},
        )
        self.assertEqual(answer_status, 200, saved)
        other_status, other = self.get_request(
            f"/api/mock/resume?attempt_id={attempt_id}", user_id="987654"
        )
        self.assertEqual(other_status, 404, other)
        submit_status, submitted = self.request("/api/mock/submit", {"attempt_id": attempt_id})
        self.assertEqual(submit_status, 200, submitted)
        resume_status, resumed = self.get_request(f"/api/mock/resume?attempt_id={attempt_id}")
        self.assertEqual(resume_status, 200, resumed)
        self.assertEqual(resumed["status"], "submitted")
        self.assertEqual(resumed["result"], submitted["result"])
        self.assertEqual(len(resumed["answer_review"]), 1)
        self.assertTrue(resumed["answer_review"][0]["is_correct"])

    def test_resume_requires_an_attempt_id(self):
        status, response = self.get_request("/api/mock/resume")
        self.assertEqual(status, 400, response)
        self.assertEqual(response["error"], "attempt_id_required")


if __name__ == "__main__":
    unittest.main()
