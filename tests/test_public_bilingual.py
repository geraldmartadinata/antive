"""Native Vercel contract; synthetic plans only, fixed clock, no external calls."""
from datetime import date
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient
from app import app
from research.fx_replay_reference import frozen_v4_fx


class PublicBilingualTests(TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def parse(self, text, *, profile="pekerja", language="id"):
        response = self.client.post(f"/profiles/{profile}/parse", json={"text": text},
                                    headers={"Accept-Language": language})
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        draft = body["draft"]
        self.assertEqual(body["intent"], draft["intent"])
        self.assertTrue(draft["requires_confirmation"])
        self.assertFalse(draft["transaction_written"])
        return draft

    def test_draft_is_independent_of_app_language_and_never_writes(self):
        english = [
            ("I’m thinking about getting a pair of shoes for Rp500k", "purchase", "Shoes", 500000),
            ("Can I afford shoes for Rp500k?", "purchase", "Shoes", 500000),
            ("I will buy a watch for IDR 850,000 in full", "purchase", "Watch", 850000),
            ("I'm looking at a monitor for Rp2m", "purchase", "Monitor", 2000000),
            ("I already paid for shoes for Rp500k", "expense", "Shoes", 500000),
            ("Just got a new phone for Rp4m", "expense", "New phone", 4000000),
            ("I bought shoes for Rp500k and bought a phone for Rp4m", "clarify", "", None),
            ("I did not buy a phone for Rp4m", "clarify", "", None),
        ]
        for profile in ("mahasiswa", "pekerja"):
            before = self.client.get(f"/profiles/{profile}").json()
            for text, intent, item, price in english:
                for ui in ("id", "en"):
                    with self.subTest(profile=profile, language=ui, text=text):
                        d = self.parse(text, language=ui, profile=profile)
                        self.assertEqual((d["language"], d["intent"], d["item"], d["price"]),
                                         ("en", intent, item, price))
                        self.assertIsNone(d["model"])
                        self.assertIsNone(d["shap"])
            with patch("antive.ai.web.model", side_effect=FileNotFoundError):
                d = self.parse("Mau beli sepatu Rp500 ribu, bayar tunai", profile=profile, language="en")
            self.assertEqual((d["language"], d["item"], d["price"], d["payment_method"]),
                             ("id", "Sepatu", 500000, "cash"))
            self.assertIsNone(d["model"])
            self.assertEqual(self.client.get(f"/profiles/{profile}").json(), before)

    def test_foreign_amount_requires_known_currency_fresh_reference_and_single_price(self):
        with frozen_v4_fx(date(2026, 12, 20)):
            d = self.parse("I just bought a phone for 1000 usd")
            self.assertEqual((d["item"], d["price"], d["intent"], d["fx_status"]), ("Phone", 18420553, "expense", "ok"))
            self.assertEqual(d["fx_quote"]["as_of"], "2026-12-18")
            self.assertTrue(d["fx_quote"]["reference_only"])
            for text in ("I bought shoes for $100", "Mau beli sepatu 500 AED", "Mau beli tas ¥500",
                         "A phone for EUR 700 or 800", "Mau beli motor 100 USD dan 400 ribu"):
                with self.subTest(text=text):
                    d = self.parse(text)
                    self.assertEqual((d["fx_status"], d["price"], d["fx_quote"]), ("clarify", None, None))
        # Both future-dated and expired quotes must fail closed (the demo profile clock is irrelevant).
        for day in (date(2026, 12, 17), date(2026, 12, 26)):
            with frozen_v4_fx(day):
                d = self.parse("I just bought a phone for 1000 USD")
                self.assertEqual((d["fx_reason"], d["price"], d["fx_quote"]), ("reference_out_of_date", None, None))

    def test_usd_50_uses_reference_until_the_eighth_utc_day(self):
        with frozen_v4_fx(date(2026, 12, 25)):
            draft = self.parse("USD 50", profile="mahasiswa")
        self.assertEqual((draft["fx_status"], draft["price"]), ("ok", 921_028))
        quote = draft["fx_quote"]
        self.assertEqual((quote["currency"], quote["amount"], quote["idr"]), ("USD", "50", 921_028))
        self.assertTrue(quote["reference_only"])

        with frozen_v4_fx(date(2026, 12, 26)):
            draft = self.parse("USD 50", profile="mahasiswa")
        self.assertEqual((draft["fx_status"], draft["fx_reason"]), ("clarify", "reference_out_of_date"))
        self.assertIsNone(draft["price"])
        self.assertIsNone(draft["fx_quote"])

    def test_installments_require_future_first_date_and_do_not_assume_missing_fees(self):
        text = "I want to buy a phone for Rp4m, pay over 6 months, Rp700k per month, first payment "
        tomorrow = self.parse(text + "tomorrow")
        self.assertEqual(tomorrow["installment"], {"months": 6, "payment": 700000, "first_due": "2026-12-23", "upfront": None})
        self.assertIsNone(self.parse(text + "today")["installment"]["first_due"])
        self.assertFalse(self.parse("I want to buy shoes for Rp500k, not because of a flash sale")["pressure"])

    def test_evaluated_guide_examples_return_selected_source_not_an_uncited_translation(self):
        examples = [
            ("How do I avoid FOMO during a flash sale?", "Gimana cara menahan FOMO karena promo flash sale?", "pressure"),
            ("How can I tell if a purchase fits my monthly budget?", "Cara tahu belanja masih muat di anggaran bulanan?", "budgeting"),
            ("How do I compare the total installment cost with the cash price?", "Cara menghitung total biaya cicilan dibandingkan harga tunai?", "installment_terms"),
            ("How do I start setting aside an emergency fund?", "Gimana mulai menyisihkan dana darurat?", "budgeting"),
            ("Why wait before buying something I am unsure about?", "Apa manfaat menunda pembelian kalau masih ragu?", "reflection"),
        ]
        for en, id_, topic in examples:
            with self.subTest(topic=topic):
                rows = [self.client.post("/api/ai/search", json={"text": prompt}).json() for prompt in (en, id_)]
                for row in rows:
                    self.assertEqual((row["status"], row["source_id"]), ("answered", topic))
                    self.assertTrue(all(c["url"].startswith("https://") for c in row["citations"]))
                    self.assertGreater(len(row["citations"]), 0)
                self.assertEqual(rows[0]["language"], "en")
                self.assertNotEqual(rows[0]["answer"], rows[1]["answer"])
                self.assertEqual(rows[0]["citations"], rows[1]["citations"])
        unknown = self.client.post("/api/ai/search", json={"text": "What's the weather in Tokyo?"}).json()
        self.assertEqual((unknown["status"], unknown["citations"]), ("abstain", []))

    def test_public_profile_writes_blocked_and_sensitive_text_rejected(self):
        for profile in ("pekerja", "mahasiswa"):
            for method, suffix in (("PATCH", ""), ("POST", "/checks"), ("POST", "/expenses")):
                res = self.client.request(method, "/profiles/" + profile + suffix, json={})
                self.assertEqual(res.status_code, 403)
        self.assertEqual(self.client.post("/profiles", json={"template":"pekerja"}).status_code, 403)
        for text in ("I bought a phone, my card PIN is 0000", "Mau beli dengan nomor rekening contoh"):
            resp = self.client.post("/profiles/pekerja/parse", json={"text": text})
            self.assertEqual(resp.status_code, 422)
            self.assertNotIn("0000", resp.text)
