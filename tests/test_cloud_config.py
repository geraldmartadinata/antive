"""Online saving: only browser-safe Supabase keys may ever reach visitors."""
import base64
import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient
from app import app, cloud_config

URL = "https://example.supabase.co"
ROOT = Path(__file__).resolve().parents[1]


def legacy(role):
    part = lambda data: base64.urlsafe_b64encode(json.dumps(data).encode()).decode().rstrip("=")
    return f"{part({'alg': 'HS256'})}.{part({'role': role})}.c2lnbmF0dXJl"


class CloudConfigTests(TestCase):
    def config(self, url=URL, key="sb_publishable_example"):
        return cloud_config({"SUPABASE_URL": url, "SUPABASE_PUBLISHABLE_KEY": key})

    def test_off_until_both_values_are_set(self):
        self.assertEqual(cloud_config({}), {"enabled": False})
        self.assertEqual(self.config(url=""), {"enabled": False})
        self.assertEqual(self.config(key=""), {"enabled": False})

    def test_publishable_and_anon_keys_are_served(self):
        for key in ("sb_publishable_example", legacy("anon")):
            self.assertEqual(self.config(url=URL + "/", key=key), {"enabled": True, "url": URL, "key": key})

    def test_secret_keys_are_never_served(self):
        for key in ("sb_secret_example", legacy("service_role"), "eyJ.broken", "postgresql://user:pass@host/db"):
            self.assertEqual(self.config(key=key), {"enabled": False}, key)

    def test_url_must_be_https_or_a_local_test_server(self):
        self.assertTrue(self.config(url="http://127.0.0.1:54321")["enabled"])
        for url in ("http://example.supabase.co", "https://example.supabase.co/x?y", "javascript:alert(1)"):
            self.assertEqual(self.config(url=url), {"enabled": False}, url)

    def test_endpoint_reads_the_environment_and_is_not_cached(self):
        with patch.dict("os.environ", {"SUPABASE_URL": URL, "SUPABASE_PUBLISHABLE_KEY": "sb_publishable_example"}):
            response = TestClient(app).get("/api/cloud/config")
        self.assertTrue(response.json()["enabled"])
        self.assertEqual(response.headers["cache-control"], "no-store")

    def test_every_table_has_row_level_security_and_no_visitor_access(self):
        sql = (ROOT / "supabase/migrations/20261225000000_antive_cloud.sql").read_text(encoding="utf-8")
        for table in ("budget_profiles", "purchase_checks", "expenses"):
            self.assertIn(f"create table public.{table}", sql)
            self.assertRegex(sql, rf"alter table public\.{table}\s+enable row level security")
            self.assertRegex(sql, rf'create policy "own rows" on public\.{table} for all to authenticated')
        self.assertNotRegex(sql, r"grant [^;]+ to [^;]*\banon\b")

    def test_shared_wishes_are_members_only(self):
        sql = (ROOT / "supabase/migrations/20261225010000_antive_shared_wishes.sql").read_text(encoding="utf-8")
        for table in ("shared_wishes", "shared_wish_members", "shared_wish_entries"):
            self.assertRegex(sql, rf"alter table public\.{table}\s+enable row level security")
        self.assertNotRegex(sql, r"grant [^;]+ to [^;]*\banon\b")
        readable = sql.split("grant select (", 1)[1].split(")", 1)[0]
        self.assertNotIn("invite_code", readable)
        # Every function that skips RLS must pin its search_path.
        self.assertEqual(sql.count("security definer"), sql.count("security definer set search_path = ''"))
