"""Small authored regression examples for the public review branch."""
import unittest
from datetime import date
from unittest.mock import patch

from fastapi.testclient import TestClient

from antive.ai.drafts import capabilities
from antive.ai.rag.antive_guidance import PurchaseSignals, template_for
from antive.parser import preview
from backend.app import create_app

TODAY = date(2027, 1, 11)


class TransactionDraftTests(unittest.TestCase):
    def test_price_range_is_not_a_scalar(self):
        cases = (
            "Mau beli laptop harga 2,4 hingga 2,8 jt",
            "Mau beli HP antara 1,5jt dan 2jt",
            "Mau beli HP harga Rp1.500.000–Rp1.700.000",
        )
        for utterance in cases:
            with self.subTest(utterance=utterance):
                self.assertIsNone(preview(utterance, TODAY)["price"])

    def test_installments_and_negation_do_not_guess_cash(self):
        for vendor in ("GoPayLater", "SPayLater", "pay-later"):
            with self.subTest(vendor=vendor):
                known = preview(f"Mau beli HP Rp1,5 juta via {vendor}", TODAY)
                self.assertEqual(known["payment_method"], "installment")
                self.assertIsNone(known["installment"]["upfront"])
                negated = preview(f"Mau beli HP Rp1,5 juta, nggak pakai {vendor}", TODAY)
                self.assertIsNone(negated["payment_method"])
                self.assertIsNone(negated["installment"])
                cash = preview(f"Mau beli HP Rp1,5 juta tunai, tidak memakai {vendor}", TODAY)
                self.assertEqual(cash["payment_method"], "cash")

    def test_unknown_upfront_is_distinct_from_zero(self):
        base = "Mau beli HP Rp1.500.000, cicilan 300rb 6 bulan, "
        cases = (
            ("DP 0, tanpa biaya admin", 0),
            ("DP Rp15.000", None),
            ("total biaya awal Rp20.000", 20_000),
            ("total biaya awal 20rb–30rb", None),
            ("total biaya awal antara 20rb dan 30rb", None),
            ("total biaya awal kira-kira 20rb", None),
            ("total biaya awal Rp20.000, total biaya awal Rp30.000", None),
        )
        for terms, expected in cases:
            with self.subTest(terms=terms):
                draft = preview(base + terms, TODAY)
                self.assertEqual(draft["price"], 1_500_000)
                self.assertEqual(draft["installment"]["upfront"], expected)

    def test_promo_negation_is_not_a_pressure_signal(self):
        negative = preview("Mau beli sepatu 275rb tunai, bukan karena promo atau fomo", TODAY)
        positive = preview("Mau beli sepatu 275rb tunai, bukan fomo tapi ada promo", TODAY)
        self.assertFalse(negative["pressure"])
        self.assertTrue(positive["pressure"])

    def test_http_missing_model_retains_fields_and_requires_confirmation(self):
        with TestClient(create_app(":memory:", rag_settings=None)) as client:
            with patch("antive.ai.web.model", side_effect=FileNotFoundError), self.assertLogs("antive.ai.web"):
                res = client.post("/profiles/pekerja/parse", json={
                    "text": "Mau beli laptop harga 2,4 hingga 2,8 jt, pakai GoPayLater",
                })
            self.assertEqual(res.status_code, 200, res.text)
            payload, draft = res.json(), res.json()["draft"]
            self.assertEqual(payload["intent"], "clarify")
            self.assertTrue(draft["requires_confirmation"])
            self.assertFalse(draft["transaction_written"])
            self.assertIsNone(draft["price"])
            self.assertIsNone(draft["shap"])
            self.assertEqual(draft["installment"], dict(payment=None, months=None, first_due=None, upfront=None))
            self.assertIn("price", payload["needs_confirmation"])

    def test_risk_off_by_default(self):
        self.assertFalse(capabilities()["experimental_risk_default"])


class ScopedGuidanceTests(unittest.TestCase):
    def test_missing_installment_beats_urgency(self):
        result = template_for(PurchaseSignals(missing_installment=True, urgent=True))
        self.assertEqual(result["source"]["id"], "installment_terms")
        self.assertIn("bukan berarti nol", result["text"])
        self.assertIn("bukan kutipan langsung", result["source_scope"])

    def test_bill_goal_and_urgency_are_distinct_questions(self):
        variants = (
            PurchaseSignals(bill_gap=True, goal_gap=True),
            PurchaseSignals(goal_gap=True),
            PurchaseSignals(urgent=True),
        )
        bill, goal, urgent = map(template_for, variants)
        self.assertIn("tagihan", bill["text"])
        self.assertIn("tabungan", goal["text"])
        self.assertEqual(urgent["context"], "urgent")
        for result in (bill, goal, urgent):
            first = result["sources"][0]
            self.assertEqual(first["url"], result["source"]["url"])
            self.assertEqual(first["id"], "budgeting")
            self.assertIn("ojk.go.id", first["url"])
