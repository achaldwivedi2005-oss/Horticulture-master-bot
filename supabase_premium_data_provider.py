"""Read-only server-side adapter for premium JSON stored in a private Supabase bucket.

The existing local provider remains the default until an explicit runtime cutover.
Never use the service key in browser/Mini App code.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen
from typing import Any

from premium_data_provider import LocalPremiumDataProvider, PremiumDataError


class SupabaseStoragePremiumDataProvider(LocalPremiumDataProvider):
    """Fetch validated premium JSON from a non-public Supabase Storage bucket."""

    DEFAULT_BUCKET = "horticulture-files"
    MAX_OBJECT_BYTES = 25 * 1024 * 1024
    TIMEOUT_SECONDS = 25

    def __init__(
        self,
        repository_root: str | os.PathLike[str] | None = None,
        *,
        supabase_url: str | None = None,
        service_key: str | None = None,
        bucket: str | None = None,
        timeout: int | None = None,
    ):
        super().__init__(repository_root)
        self.supabase_url = (supabase_url or os.getenv("SUPABASE_URL") or "").rstrip("/")
        self.service_key = service_key or os.getenv("SUPABASE_SERVICE_ROLE_KEY") or ""
        self.bucket = bucket or os.getenv("SUPABASE_PREMIUM_BUCKET") or self.DEFAULT_BUCKET
        self.timeout = int(timeout or self.TIMEOUT_SECONDS)
        if not self.supabase_url or not self.service_key:
            raise PremiumDataError(
                "Private premium storage is not configured; set SUPABASE_URL and "
                "SUPABASE_SERVICE_ROLE_KEY on the server."
            )
        if not self.supabase_url.startswith("https://") and not self.supabase_url.startswith("http://127.0.0.1"):
            raise PremiumDataError("Supabase URL must use HTTPS.")
        if not self.bucket or "/" in self.bucket or ".." in self.bucket:
            raise PremiumDataError("Invalid private premium storage bucket name.")

    def _object_key(self, local_path: Path) -> str:
        try:
            relative = local_path.resolve().relative_to(self.root)
        except ValueError as exc:
            raise PremiumDataError("Premium object path is outside the repository root.") from exc
        parts = relative.parts
        if not parts or any(part in {"", ".", ".."} for part in parts):
            raise PremiumDataError("Invalid premium object path.")
        return "/".join(parts)

    def _download_object(self, object_key: str, *, optional: bool = False) -> bytes | None:
        parts = object_key.split("/")
        if not parts or any(part in {"", ".", ".."} for part in parts):
            raise PremiumDataError("Invalid private premium object key.")
        encoded_bucket = quote(self.bucket, safe="")
        encoded_key = "/".join(quote(part, safe="") for part in parts)
        url = f"{self.supabase_url}/storage/v1/object/authenticated/{encoded_bucket}/{encoded_key}"
        request = Request(url, headers={
            "apikey": self.service_key,
            "Authorization": f"Bearer {self.service_key}",
            "Accept": "application/octet-stream",
        }, method="GET")
        try:
            with urlopen(request, timeout=self.timeout) as response:
                payload = response.read(self.MAX_OBJECT_BYTES + 1)
        except HTTPError as exc:
            if optional and exc.code == 404:
                return None
            if exc.code in (401, 403):
                raise PremiumDataError("Private premium storage authentication or access was rejected.") from exc
            if exc.code == 404:
                raise PremiumDataError(f"Required private premium object is missing: {object_key}") from exc
            raise PremiumDataError(f"Private premium storage request failed (HTTP {exc.code}).") from exc
        except (URLError, TimeoutError, OSError) as exc:
            raise PremiumDataError("Private premium storage could not be reached.") from exc
        if len(payload) > self.MAX_OBJECT_BYTES:
            raise PremiumDataError(f"Private premium object exceeds the {self.MAX_OBJECT_BYTES}-byte limit.")
        if not payload:
            raise PremiumDataError(f"Private premium object is empty: {object_key}")
        return payload

    def _read_json(self, path: Path, label: str) -> dict[str, Any]:
        key = self._object_key(path)
        payload = self._download_object(key)
        try:
            value = json.loads(payload.decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError) as exc:
            raise PremiumDataError(f"{label} could not be read as valid UTF-8 JSON") from exc
        if not isinstance(value, dict):
            raise PremiumDataError(f"{label} must be a JSON object")
        return value

    def load_matching_overrides(self) -> dict[str, Any]:
        path = self.icar_dir / "matching_overrides.json"
        payload = self._download_object(self._object_key(path), optional=True)
        if payload is None:
            return {}
        try:
            overrides = json.loads(payload.decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError) as exc:
            raise PremiumDataError("ICAR matching overrides could not be read as valid UTF-8 JSON") from exc
        if not isinstance(overrides, dict):
            raise PremiumDataError("ICAR matching overrides must be a JSON object")
        for paper_key, paper_overrides in overrides.items():
            if not isinstance(paper_key, str) or not isinstance(paper_overrides, dict):
                raise PremiumDataError("ICAR matching overrides have an invalid structure")
        return overrides

    def load_icar_seed_bundle(self) -> dict[str, Any] | None:
        path = self.root / "data" / "icar_pyq_seed.json"
        payload = self._download_object(self._object_key(path), optional=True)
        if payload is None:
            return None
        try:
            bundle = json.loads(payload.decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError) as exc:
            raise PremiumDataError("ICAR seed bundle could not be read as valid UTF-8 JSON") from exc
        if not isinstance(bundle, dict) or not isinstance(bundle.get("datasets"), list):
            raise PremiumDataError("ICAR seed bundle has no valid datasets list")
        return bundle
