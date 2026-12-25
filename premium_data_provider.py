"""Read-only local adapter for premium educational payloads.

This module is intentionally not wired into bot.py yet. It establishes and tests
an additive provider boundary while the existing production loaders remain
unchanged. A future private-storage adapter must implement the same return
contracts and pass the same integrity tests before any caller is switched.
"""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path
from typing import Any


ICAR_TEST_PREFIX = "icar_phd_jrf_srf__"


class PremiumDataError(ValueError):
    """Raised when a premium payload is missing, malformed, or inconsistent."""


class LocalPremiumDataProvider:
    """Read-only provider preserving the existing JSON payload shapes."""

    def __init__(self, repository_root: str | os.PathLike[str] | None = None):
        self.root = Path(repository_root or Path(__file__).resolve().parent).resolve()
        self.icar_dir = self.root / "data" / "icar_phd_jrf_srf"

    def _read_json(self, path: Path, label: str) -> dict[str, Any]:
        try:
            with path.open("r", encoding="utf-8") as source:
                value = json.load(source)
        except FileNotFoundError as exc:
            raise PremiumDataError(f"{label} is unavailable") from exc
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise PremiumDataError(f"{label} could not be read as valid JSON") from exc
        if not isinstance(value, dict):
            raise PremiumDataError(f"{label} must be a JSON object")
        return value

    def load_icar_catalog(self) -> dict[str, Any]:
        catalog = self._read_json(self.icar_dir / "catalog.json", "ICAR catalog")
        tests = catalog.get("tests")
        if not isinstance(tests, list):
            raise PremiumDataError("ICAR catalog has no valid tests list")
        seen = set()
        for entry in tests:
            if not isinstance(entry, dict):
                raise PremiumDataError("ICAR catalog contains an invalid test entry")
            test_id = str(entry.get("test_id") or "").strip()
            filename = entry.get("file")
            if not test_id.startswith(ICAR_TEST_PREFIX) or test_id in seen:
                raise PremiumDataError("ICAR catalog contains an invalid or duplicate test ID")
            if not isinstance(filename, str) or not filename.endswith(".json") or Path(filename).name != filename:
                raise PremiumDataError("ICAR catalog contains an unsafe paper filename")
            seen.add(test_id)
        return catalog

    def load_matching_overrides(self) -> dict[str, Any]:
        path = self.icar_dir / "matching_overrides.json"
        if not path.is_file():
            return {}
        overrides = self._read_json(path, "ICAR matching overrides")
        for paper_key, paper_overrides in overrides.items():
            if not isinstance(paper_key, str) or not isinstance(paper_overrides, dict):
                raise PremiumDataError("ICAR matching overrides have an invalid structure")
        return overrides

    def load_icar_test(self, test_id: str) -> dict[str, Any] | None:
        test_id = str(test_id or "").strip()
        if not test_id.startswith(ICAR_TEST_PREFIX):
            return None
        catalog = self.load_icar_catalog()
        entry = next((item for item in catalog["tests"] if str(item.get("test_id")) == test_id), None)
        if entry is None:
            return None
        expected_count = int(entry.get("question_count") or 120)
        filename = entry["file"]
        test = self._read_json(self.icar_dir / filename, "ICAR paper")
        if str(test.get("test_id") or "") != test_id:
            raise PremiumDataError("ICAR paper identity does not match its catalog entry")
        questions = test.get("questions")
        if not isinstance(questions, list) or len(questions) != expected_count:
            raise PremiumDataError("ICAR paper question count does not match its catalog entry")

        # Work on a private copy: applying display overrides must never mutate
        # cached/raw payloads or source files.
        result = copy.deepcopy(test)
        paper_key = test_id[len(ICAR_TEST_PREFIX):]
        paper_overrides = self.load_matching_overrides().get(paper_key, {})
        for question in result["questions"]:
            if not isinstance(question, dict):
                continue
            source_id = str(question.get("source_question_id") or question.get("id") or "")
            corrected = paper_overrides.get(source_id)
            if not isinstance(corrected, list) or len(corrected) != 2:
                continue
            list1_values, list2_values = corrected
            if not isinstance(list1_values, list) or len(list1_values) != 4:
                continue
            if not isinstance(list2_values, list) or len(list2_values) not in (4, 5):
                continue
            question["list1"] = [
                {"label": label, "text": str(value)}
                for label, value in zip(("A", "B", "C", "D"), list1_values)
            ]
            question["list2"] = [
                {"label": label, "text": str(value)}
                for label, value in zip(("I", "II", "III", "IV", "V"), list2_values)
            ]
            question["list1_title"] = "List I"
            question["list2_title"] = "List II"
            question["matching_rows"] = []
        return result

    def load_icar_seed_bundle(self) -> dict[str, Any] | None:
        path = self.root / "data" / "icar_pyq_seed.json"
        if not path.is_file():
            return None
        bundle = self._read_json(path, "ICAR seed bundle")
        datasets = bundle.get("datasets")
        if not isinstance(datasets, list):
            raise PremiumDataError("ICAR seed bundle has no valid datasets list")
        return bundle

    def read_handbook_series_asset(self) -> str:
        path = self.root / "miniapp_handbook_series.js"
        try:
            return path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            raise PremiumDataError("Handbook series asset is unavailable") from exc
