"""Safely copy approved ICAR JSON payloads to a private Supabase Storage bucket.

Default mode is dry-run. Pass --upload to send files. Existing objects are never
replaced; a conflict stops the run for manual reconciliation.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

MAX_OBJECT_BYTES = 25 * 1024 * 1024
DEFAULT_BUCKET = "horticulture-files"


def collect_sources(root: Path) -> list[tuple[Path, str]]:
    data = root / "data"
    icar_dir = data / "icar_phd_jrf_srf"
    catalog_path = icar_dir / "catalog.json"
    try:
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("Unable to read the ICAR catalog from the source repository.") from exc
    tests = catalog.get("tests") if isinstance(catalog, dict) else None
    if not isinstance(tests, list) or len(tests) != int(catalog.get("total_papers") or -1):
        raise ValueError("ICAR catalog paper count is invalid; refusing upload.")

    sources: list[tuple[Path, str]] = []
    for name in ("catalog.json", "matching_overrides.json"):
        path = icar_dir / name
        if path.is_file():
            sources.append((path, f"icar_phd_jrf_srf/{name}"))
    seen = set()
    for entry in tests:
        if not isinstance(entry, dict):
            raise ValueError("ICAR catalog contains an invalid entry.")
        test_id = str(entry.get("test_id") or "")
        filename = entry.get("file")
        if not test_id.startswith("icar_phd_jrf_srf__") or not isinstance(filename, str) or Path(filename).name != filename or not filename.endswith(".json"):
            raise ValueError("ICAR catalog contains an unsafe test ID or filename.")
        if test_id in seen:
            raise ValueError("ICAR catalog contains duplicate test IDs.")
        seen.add(test_id)
        path = icar_dir / filename
        try:
            paper = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"Unable to read ICAR paper {filename}.") from exc
        if paper.get("test_id") != test_id or not isinstance(paper.get("questions"), list) or len(paper["questions"]) != int(entry.get("question_count") or 120):
            raise ValueError(f"ICAR paper identity or question count mismatch: {filename}.")
        sources.append((path, f"icar_phd_jrf_srf/{filename}"))

    seed_path = data / "icar_pyq_seed.json"
    if seed_path.is_file():
        try:
            bundle = json.loads(seed_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise ValueError("Unable to read ICAR PYQ seed bundle.") from exc
        datasets = bundle.get("datasets") if isinstance(bundle, dict) else None
        if not isinstance(datasets, list):
            raise ValueError("ICAR PYQ seed bundle has no datasets list.")
        total = sum(len(item.get("questions", [])) for item in datasets if isinstance(item, dict))
        if total != int(bundle.get("total_questions") or -1):
            raise ValueError("ICAR PYQ seed total does not match its declared total.")
        sources.append((seed_path, "icar_pyq_seed.json"))
    return sources


def upload_file(url: str, key: str, bucket: str, source: Path, object_key: str) -> None:
    encoded_bucket = quote(bucket, safe="")
    encoded_key = "/".join(quote(part, safe="") for part in object_key.split("/"))
    endpoint = f"{url.rstrip('/')}/storage/v1/object/{encoded_bucket}/{encoded_key}"
    payload = source.read_bytes()
    request = Request(endpoint, data=payload, method="POST", headers={
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        "x-upsert": "false",
    })
    try:
        with urlopen(request, timeout=45) as response:
            if response.status not in (200, 201):
                raise RuntimeError(f"Upload failed for {object_key}: HTTP {response.status}.")
    except HTTPError as exc:
        if exc.code == 409:
            raise RuntimeError(f"Object already exists; refusing to overwrite: {object_key}.") from exc
        detail = exc.read(500).decode("utf-8", "replace")
        if exc.code == 400 and "mime" in detail.lower():
            raise RuntimeError("Bucket MIME allowlist must include application/json before upload.") from exc
        raise RuntimeError(f"Upload failed for {object_key}: HTTP {exc.code}.") from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(f"Could not reach Supabase Storage while uploading {object_key}.") from exc


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--upload", action="store_true", help="Actually upload. Without this flag, only validate and print the plan.")
    args = parser.parse_args()
    sources = collect_sources(args.source_root.resolve())
    for path, object_key in sources:
        size = path.stat().st_size
        if size <= 0 or size > MAX_OBJECT_BYTES:
            raise SystemExit(f"Invalid object size for {object_key}: {size} bytes.")
        print(f"{'UPLOAD' if args.upload else 'DRY-RUN'} {object_key} ({size} bytes)")
    if not args.upload:
        print(f"Validated {len(sources)} JSON objects. No data was uploaded.")
        return 0

    url = os.getenv("SUPABASE_URL", "").strip()
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    bucket = os.getenv("SUPABASE_PREMIUM_BUCKET", DEFAULT_BUCKET).strip()
    if not url.startswith("https://") or not key or not bucket:
        raise SystemExit("Set SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY and SUPABASE_PREMIUM_BUCKET on this trusted server.")
    for path, object_key in sources:
        upload_file(url, key, bucket, path, object_key)
    print(f"Uploaded {len(sources)} JSON objects to private bucket '{bucket}'.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
