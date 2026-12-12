"""Seed the isolated staging SQLite database with the published Handbook series snapshot.

This module is used only by the API-only staging service when it is not connected
to PostgreSQL. It never connects to Supabase and never runs in the production bot.
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
import time
from typing import Any

SNAPSHOT_RELATIVE_DIR = os.path.join(
    "backups", "handbook_horticulture_2026_supabase_snapshot_2026-12-13"
)
GROUP_FILES = {
    "Basic Horticulture": ("basic_horticulture.json", 6),
    "Pomology": ("pomology.json", 9),
    "Olericulture": ("olericulture.json", 8),
}
PAGE_MARKER = re.compile(r"(?i)\b(?:printed\s+)?p{1,2}\.?\s*\d+\b|\bpage\s+\d+\b")


def _load_snapshot(repo_root: str) -> tuple[list[dict[str, Any]], int]:
    folder = os.path.join(repo_root, SNAPSHOT_RELATIVE_DIR)
    manifest_path = os.path.join(folder, "manifest.json")
    with open(manifest_path, "r", encoding="utf-8") as handle:
        manifest = json.load(handle)
    if manifest.get("total_sets") != 23 or manifest.get("total_questions") != 1380:
        raise ValueError("Handbook snapshot manifest must describe exactly 23 sets / 1,380 questions.")

    records: list[dict[str, Any]] = []
    total_questions = 0
    for group, (filename, expected_sets) in GROUP_FILES.items():
        path = os.path.join(folder, filename)
        with open(path, "r", encoding="utf-8") as handle:
            bundle = json.load(handle)
        if bundle.get("snapshot_kind") != "read_only_published_mock_tests_backup":
            raise ValueError(f"Unrecognised snapshot format in {filename}.")
        if bundle.get("group") != group or bundle.get("total_sets") != expected_sets:
            raise ValueError(f"Unexpected group or set count in {filename}.")
        group_records = bundle.get("sets")
        if not isinstance(group_records, list) or len(group_records) != expected_sets:
            raise ValueError(f"{group} must contain exactly {expected_sets} sets.")

        seen_numbers: set[int] = set()
        for record in group_records:
            test_id = str(record.get("test_id") or "").strip()
            status = str(record.get("status") or "").strip()
            data = record.get("data")
            if not test_id.startswith("hm_handbook_2026_"):
                raise ValueError(f"Unexpected Handbook test_id: {test_id!r}.")
            if status not in {"published", "upcoming"}:
                raise ValueError(f"{test_id} has unexpected staging status {status!r}.")
            if not isinstance(data, dict) or data.get("series_group") != group:
                raise ValueError(f"{test_id} has mismatched group metadata.")
            set_number = int(data.get("set_number") or 0)
            if set_number < 1 or set_number in seen_numbers:
                raise ValueError(f"{group} has a missing or duplicate set number.")
            seen_numbers.add(set_number)

            questions = data.get("questions")
            if not isinstance(questions, list) or len(questions) != 60:
                raise ValueError(f"{test_id} must contain exactly 60 questions.")
            for index, question in enumerate(questions, 1):
                label = f"{test_id} Q{index}"
                if not str(question.get("question") or question.get("text") or "").strip():
                    raise ValueError(f"{label} has no question text.")
                options = question.get("options")
                if not isinstance(options, list) or len(options) != 4:
                    raise ValueError(f"{label} must have exactly four options.")
                if not isinstance(question.get("correct"), int) or isinstance(question.get("correct"), bool) or not 0 <= question["correct"] < 4:
                    raise ValueError(f"{label} has an invalid correct-answer index.")
                if not str(question.get("explanation") or "").strip():
                    raise ValueError(f"{label} has no explanation.")
                stem_and_options = " ".join(
                    [str(question.get("question") or question.get("text") or ""), *map(str, options)]
                )
                if PAGE_MARKER.search(stem_and_options):
                    raise ValueError(f"{label} includes a page number in its question or options.")
            total_questions += len(questions)
            records.append({"test_id": test_id, "status": status, "data": data})

        if seen_numbers != set(range(1, expected_sets + 1)):
            raise ValueError(f"{group} set numbers must be consecutive from 1 to {expected_sets}.")

    if len(records) != 23 or total_questions != 1380:
        raise ValueError("Handbook snapshot is incomplete; expected 23 sets / 1,380 questions.")
    return records, total_questions


def seed_staging_handbook_series_from_repo(db_path: str, repo_root: str) -> dict[str, Any]:
    """Idempotently insert the 23 published Handbook sets into staging SQLite only."""
    if not db_path or db_path == ":memory:":
        raise ValueError("A file-backed staging SQLite database path is required.")
    records, total_questions = _load_snapshot(repo_root)
    if not os.path.isfile(db_path):
        raise FileNotFoundError(f"Staging database does not exist after initialisation: {db_path}")

    connection = sqlite3.connect(db_path, timeout=20)
    inserted = 0
    updated = 0
    unchanged = 0
    now = str(int(time.time()))
    try:
        table = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='mock_tests'"
        ).fetchone()
        if not table:
            raise RuntimeError("mock_tests table was not created by the normal database initialiser.")
        for record in records:
            encoded = json.dumps(record["data"], ensure_ascii=False)
            existing = connection.execute(
                "SELECT status,data FROM mock_tests WHERE test_id=?",
                (record["test_id"],),
            ).fetchone()
            if existing is None:
                connection.execute(
                    "INSERT INTO mock_tests"
                    "(test_id,status,starts_at,data,created_at,updated_at) VALUES(?,?,NULL,?,?,?)",
                    (record["test_id"], record["status"], encoded, now, now),
                )
                inserted += 1
            elif existing[0] != record["status"] or existing[1] != encoded:
                connection.execute(
                    "UPDATE mock_tests SET status=?,data=?,updated_at=? WHERE test_id=?",
                    (record["status"], encoded, now, record["test_id"]),
                )
                updated += 1
            else:
                unchanged += 1
        connection.commit()
        stored = connection.execute(
            "SELECT COUNT(*) FROM mock_tests WHERE test_id LIKE 'hm_handbook_2026_%'"
        ).fetchone()[0]
        if stored != 23:
            raise RuntimeError(f"Staging database contains {stored} Handbook sets after seed; expected 23.")
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    return {
        "sets": len(records),
        "questions": total_questions,
        "inserted_sets": inserted,
        "updated_sets": updated,
        "unchanged_sets": unchanged,
        "database": "staging SQLite",
    }
