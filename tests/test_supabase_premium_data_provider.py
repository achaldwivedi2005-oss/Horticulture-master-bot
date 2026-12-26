import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from premium_data_provider import PremiumDataError
from supabase_premium_data_provider import SupabaseStoragePremiumDataProvider


OBJECTS = {}
REQUESTS = []


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        REQUESTS.append((self.path, self.headers.get("apikey"), self.headers.get("Authorization")))
        key = unquote(urlsplit(self.path).path.split("/storage/v1/object/authenticated/test-bucket/", 1)[-1])
        payload = OBJECTS.get(key)
        if payload is None:
            self.send_response(404); self.end_headers(); return
        self.send_response(200); self.send_header("Content-Length", str(len(payload))); self.end_headers(); self.wfile.write(payload)
    def log_message(self, *args):
        pass


class SupabaseStorageProviderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.thread.join(); cls.server.server_close()

    def setUp(self):
        OBJECTS.clear(); REQUESTS.clear()
        self.root = Path("/tmp/hm-provider-test-root")
        self.provider = SupabaseStoragePremiumDataProvider(
            self.root, supabase_url=self.url, service_key="server-secret",
            bucket="test-bucket", timeout=2,
        )

    def put_json(self, key, value):
        OBJECTS[key] = json.dumps(value).encode("utf-8")

    def test_load_catalog_and_paper_from_private_objects(self):
        test_id = "icar_phd_jrf_srf__2024_fruit_science"
        self.put_json("data/icar_phd_jrf_srf/catalog.json", {
            "tests": [{"test_id": test_id, "file": "paper.json", "question_count": 1}]
        })
        self.put_json("data/icar_phd_jrf_srf/paper.json", {
            "test_id": test_id,
            "questions": [{"id": "Q1", "question": "Q?", "options": ["a", "b"], "correct": 0, "explanation": "why"}]
        })
        paper = self.provider.load_icar_test(test_id)
        self.assertEqual(paper["questions"][0]["id"], "Q1")
        self.assertTrue(all(r[1] == "server-secret" and r[2] == "Bearer server-secret" for r in REQUESTS))

    def test_matching_overrides_optional_when_missing(self):
        self.assertEqual(self.provider.load_matching_overrides(), {})

    def test_seed_bundle_optional_when_missing(self):
        self.assertIsNone(self.provider.load_icar_seed_bundle())

    def test_required_object_missing_fails_closed(self):
        with self.assertRaises(PremiumDataError):
            self.provider.load_icar_catalog()

    def test_malformed_json_fails_closed(self):
        OBJECTS["data/icar_phd_jrf_srf/catalog.json"] = b"not-json"
        with self.assertRaises(PremiumDataError):
            self.provider.load_icar_catalog()

    def test_missing_credentials_rejected(self):
        with self.assertRaises(PremiumDataError):
            SupabaseStoragePremiumDataProvider(self.root, supabase_url=self.url, service_key="", bucket="test-bucket")

    def test_path_traversal_rejected(self):
        with self.assertRaises(PremiumDataError):
            self.provider._download_object("../secrets.json")


if __name__ == "__main__":
    unittest.main()
