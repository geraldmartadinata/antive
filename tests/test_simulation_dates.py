"""Regression coverage for the shared seed clock and unmodified persisted data."""
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from fastapi.testclient import TestClient

from app import app as public_app
from backend.app import create_app
from backend.store import Store


class SimulationSeedTests(TestCase):
    def test_public_seed_dates_and_spending_rooms_match_expected_offsets(self):
        with TestClient(public_app) as client:
            for profile, expected_due, room in (
                ("pekerja", [("kos", "2026-12-25"), ("dana-darurat", "2026-12-25")], 600_000),
                ("mahasiswa", [("praktikum", "2026-12-24"), ("dana-darurat", "2026-12-25")], 245_000),
            ):
                with self.subTest(profile=profile):
                    path = f"/profiles/{profile}"
                    row = client.get(path).json()
                    settings, budget = row["settings"], row["budget"]
                    self.assertEqual((settings["today"], budget["today"], budget["room"]),
                                     ("2026-12-22", "2026-12-22", room))
                    self.assertEqual((settings["income"]["next_on"], budget["next_income"]["on"]),
                                     ("2026-12-26", "2026-12-26"))
                    self.assertEqual([(item["id"], item["due"]) for item in settings["obligations"]], expected_due)
                    self.assertEqual(client.get(path + "/expenses").json()[0]["on"], "2026-12-21")
                    self.assertEqual(client.post(path + "/advance", json={"to": "2026-12-26"}).status_code, 403)

    def test_fresh_profiles_and_explicit_reset_use_the_new_seed_dates(self):
        with TestClient(create_app(":memory:", rag_settings=None)) as client:
            row = client.post("/profiles", json={"template": "pekerja", "id": "uji-tanggal"}).json()
            path = "/profiles/uji-tanggal"
            self.assertEqual(row["settings"]["today"], "2026-12-22")
            explicit = {"item": "Ponsel", "price": 600_000, "installment": {
                "payment": 100_000, "months": 6, "first_due": "2027-01-25", "upfront": 0}}
            check = client.post(path + "/checks", json=explicit).json()
            self.assertEqual(check["installment"]["first_due"], "2027-01-25")
            advance = client.post(path + "/advance", json={"to": "2026-12-26"}).json()
            self.assertEqual(advance["budget"]["today"], "2026-12-26")
            self.assertEqual(client.get(f"{path}/checks/{check['id']}").json()["installment"]["first_due"],
                             "2027-01-25")
            reset = client.post(path + "/reset").json()
            self.assertEqual(reset["settings"]["today"], "2026-12-22")
            self.assertEqual(client.get(path + "/checks").json(), [])

    def test_opening_an_existing_writable_store_does_not_rebase_saved_dates(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "persisted.sqlite"
            before = Store(path)
            try:
                saved = before.reset("profil-uji", "pekerja", "Profil uji")
                saved["budget"]["today"] = date(2027, 2, 8).isoformat()
                saved["budget"]["obligations"][0]["due"] = "2027-02-24"
                saved["budget"]["income"]["next_on"] = "2027-02-26"
                before.put(saved)
            finally:
                before.db.close()
            after = Store(path)
            try:
                self.assertEqual(after.get("profil-uji"), saved)
            finally:
                after.db.close()
