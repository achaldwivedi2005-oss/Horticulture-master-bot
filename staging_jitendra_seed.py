"""Staging-only, idempotent publisher for Basic Horticulture — Jitendra Singh."""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import sqlite3
import time
from typing import Any

SERIES_CODE = "BASIC_HORTICULTURE_JITENDRA_SINGH_2026"
SERIES_NAME = "BASIC HORTICULTURE · JITENDRA SINGH"
BRAND_TAG = "BASIC HORTICULTURE BY JITENDRA SINGH"
BOOK_TITLE = "Basic Horticulture — Jitendra Singh"
SNAPSHOT_DIR = os.path.join("backups", "basic_horticulture_jitendra_singh_2026")
EXPECTED_FAMILY_MIX = {
    "direct": 59,
    "matching": 10,
    "sequence": 3,
    "assertion_reason": 2,
    "statement_combination": 1,
}


def _load_records(repo_root: str) -> tuple[list[dict[str, Any]], int]:
    folder = os.path.join(repo_root, SNAPSHOT_DIR)
    manifest_path = os.path.join(folder, "manifest.json")
    with open(manifest_path, "r", encoding="utf-8") as handle:
        manifest = json.load(handle)

    if manifest.get("series_code") != SERIES_CODE:
        raise ValueError("Jitendra Singh manifest has an unexpected series code.")
    if manifest.get("source_status") != "DRAFT_NOT_PUBLISHED":
        raise ValueError("Source manifest must retain DRAFT_NOT_PUBLISHED status.")
    if manifest.get("total_sets") != 8 or manifest.get("questions_per_set") != 75:
        raise ValueError("Jitendra Singh manifest must describe eight sets of 75 questions.")
    if manifest.get("total_questions") != 600:
        raise ValueError("Jitendra Singh manifest must describe 600 questions.")

    set_entries = manifest.get("sets")
    if not isinstance(set_entries, list) or len(set_entries) != 8:
        raise ValueError("Jitendra Singh manifest must list exactly eight set files.")

    seen_ids: set[str] = set()
    records: list[dict[str, Any]] = []
    total_questions = 0
    for expected_number, entry in enumerate(set_entries, 1):
        if not isinstance(entry, dict) or int(entry.get("set_number", 0)) != expected_number:
            raise ValueError(f"Jitendra Singh set sequence is invalid at set {expected_number}.")
        filename = str(entry.get("file") or "")
        if filename != f"set-{expected_number:02d}.json.gz":
            raise ValueError(f"Unexpected backup filename for set {expected_number}.")
        path = os.path.join(folder, filename)
        with open(path, "rb") as raw_handle:
            compressed = raw_handle.read()
        expected_compressed_sha = str(entry.get("gzip_sha256") or "")
        if not expected_compressed_sha or hashlib.sha256(compressed).hexdigest() != expected_compressed_sha:
            raise ValueError(f"Compressed backup checksum failed for set {expected_number}.")

        import io
        with gzip.GzipFile(fileobj=io.BytesIO(compressed), mode="rb") as handle:
            raw_json = handle.read()
        expected_json_sha = str(entry.get("sha256") or "")
        if not expected_json_sha or hashlib.sha256(raw_json).hexdigest() != expected_json_sha:
            raise ValueError(f"JSON checksum failed for set {expected_number}.")
        source_set = json.loads(raw_json.decode("utf-8"))

        if source_set.get("series_code") != SERIES_CODE or source_set.get("status") != "draft":
            raise ValueError(f"Set {expected_number} source metadata is not a draft from this series.")
        if int(source_set.get("set_number", 0)) != expected_number:
            raise ValueError(f"Set {expected_number} metadata has the wrong set number.")
        questions = source_set.get("questions")
        if not isinstance(questions, list) or len(questions) != 75:
            raise ValueError(f"Set {expected_number} must contain exactly 75 questions.")

        family_counts: dict[str, int] = {}
        for position, question in enumerate(questions, 1):
            label = f"Set {expected_number} question {position}"
            if not isinstance(question, dict) or not str(question.get("question") or "").strip():
                raise ValueError(f"{label} has no question text.")
            options = question.get("options")
            if not isinstance(options, list) or len(options) != 4 or any(not str(x).strip() for x in options):
                raise ValueError(f"{label} must have four non-empty options.")
            answer = question.get("correct")
            if isinstance(answer, bool) or not isinstance(answer, int) or not 0 <= answer < 4:
                raise ValueError(f"{label} has an invalid correct answer index.")
            if not str(question.get("explanation") or "").strip():
                raise ValueError(f"{label} has no explanation.")
            page_reference = str(question.get("page_reference") or question.get("book_reference") or "").strip()
            reference_pages = question.get("reference_pages")
            if not page_reference and not (isinstance(reference_pages, list) and reference_pages):
                raise ValueError(f"{label} has no printed/source page reference.")
            question_id = str(question.get("question_id") or "").strip()
            if not question_id or question_id in seen_ids:
                raise ValueError(f"{label} has a missing or duplicate question ID.")
            seen_ids.add(question_id)
            family = str(question.get("format_family") or "")
            family_counts[family] = family_counts.get(family, 0) + 1
        if family_counts != EXPECTED_FAMILY_MIX:
            raise ValueError(f"Set {expected_number} has unexpected question-family counts: {family_counts}.")

        # Stable server/frontend question key, without modifying the archived source.
        runtime_questions = []
        for question in questions:
            item = dict(question)
            item["id"] = str(item.get("question_id"))
            item.setdefault("book_title", BOOK_TITLE)
            item.setdefault("book_author", "Jitendra Singh")
            runtime_questions.append(item)

        metadata = {
            "title": str(source_set.get("title") or f"Basic Horticulture · Set {expected_number:02d}"),
            "questions": runtime_questions,
            "question_count": 75,
            "duration_minutes": int(source_set.get("duration_minutes") or 120),
            "marking": source_set.get("marking") or {"correct": 4, "incorrect": 1},
            "test_type": "test_series",
            "series_category": "General Horticulture",
            "series_group": "Basic Horticulture",
            "series_name": SERIES_NAME,
            "series_code": SERIES_CODE,
            "series_order": 1000 + expected_number,
            "set_number": expected_number,
            "difficulty_label": str(source_set.get("difficulty_label") or ""),
            "exam_level": str(source_set.get("exam_level") or "CUET / ICAR JRF / SRF / NET"),
            "access_tier": "premium",
            "series_badge": BRAND_TAG,
            "brand_tag": BRAND_TAG,
            "is_handbook_series": False,
            "book_title": BOOK_TITLE,
            "book_tag": BOOK_TITLE,
            "book_author": "Jitendra Singh",
            "source_file": str(source_set.get("source_file") or "basic horticulture jitendra singh.pdf"),
            "coverage": str(source_set.get("coverage") or ""),
            "chapter_tag": str(source_set.get("coverage") or ""),
            "printed_page_coverage": str(source_set.get("printed_page_coverage") or ""),
            "source_validation_note": str(source_set.get("source_validation_note") or ""),
            "source_status": "DRAFT_NOT_PUBLISHED",
            "publication_status": "published",
        }
        test_id = f"basic_horticulture_jitendra_singh_2026_set_{expected_number:02d}"
        records.append({"test_id": test_id, "status": "published", "data": metadata})
        total_questions += len(runtime_questions)

    if len(seen_ids) != 600 or total_questions != 600:
        raise ValueError("Jitendra Singh source integrity check failed: expected 600 unique questions.")
    return records, total_questions


def seed_staging_jitendra_series_from_repo(db_path: str, repo_root: str) -> dict[str, Any]:
    """Publish only these eight sets into the dedicated staging SQLite database."""
    if not db_path or db_path == ":memory:":
        raise ValueError("A file-backed staging SQLite database path is required.")
    records, total_questions = _load_records(repo_root)
    if not os.path.isfile(db_path):
        raise FileNotFoundError(f"Staging database does not exist after initialisation: {db_path}")

    connection = sqlite3.connect(db_path, timeout=20)
    inserted = updated = unchanged = 0
    now = str(int(time.time()))
    try:
        exists = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='mock_tests'"
        ).fetchone()
        if not exists:
            raise RuntimeError("mock_tests table was not created by the normal database initialiser.")

        for record in records:
            encoded = json.dumps(record["data"], ensure_ascii=False, separators=(",", ":"))
            old = connection.execute(
                "SELECT status,data FROM mock_tests WHERE test_id=?",
                (record["test_id"],),
            ).fetchone()
            if old is None:
                connection.execute(
                    "INSERT INTO mock_tests(test_id,status,starts_at,data,created_at,updated_at) "
                    "VALUES(?,?,NULL,?,?,?)",
                    (record["test_id"], "published", encoded, now, now),
                )
                inserted += 1
                continue
            old_status, old_json = old
            try:
                old_data = json.loads(old_json or "{}")
            except Exception as exc:
                raise RuntimeError(f"Existing Jitendra test {record['test_id']} is unreadable.") from exc
            if old_data.get("series_code") != SERIES_CODE:
                raise RuntimeError(f"Refusing to overwrite unrelated test {record['test_id']}.")
            if old_status not in {"draft", "published"}:
                raise RuntimeError(f"Refusing to change unexpected status {old_status!r} for {record['test_id']}.")
            if old_status == "published" and old_json == encoded:
                unchanged += 1
            else:
                connection.execute(
                    "UPDATE mock_tests SET status='published',data=?,updated_at=? WHERE test_id=?",
                    (encoded, now, record["test_id"]),
                )
                updated += 1

        connection.commit()
        stored = connection.execute(
            "SELECT COUNT(*) FROM mock_tests WHERE test_id LIKE 'basic_horticulture_jitendra_singh_2026_set_%'"
        ).fetchone()[0]
        if stored != 8:
            raise RuntimeError(f"Staging database has {stored} Jitendra sets; expected 8.")
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    return {
        "series": SERIES_NAME,
        "sets": len(records),
        "questions": total_questions,
        "inserted_sets": inserted,
        "updated_sets": updated,
        "unchanged_sets": unchanged,
        "status": "published",
        "access_tier": "premium",
        "database": "staging SQLite",
    }
