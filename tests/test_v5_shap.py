"""Open synthetic regression cases only: no locked test evaluation."""
import csv
import math
from datetime import date
from pathlib import Path
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from app import app
from antive.ai.explain.contrast import explain_contrast
from research.fx_replay_reference import frozen_v4_fx


class FullDecisionTraceTests(unittest.TestCase):
    def test_u3_and_draft_label_match_on_both_public_routes(self):
        text = "helm lunas lewat transfer sebesar 185 ribu"
        with TestClient(app) as client:
            body = client.post("/api/parse", json={"text": text, "today": "2026-12-30"}).json()
            audit = client.post("/api/ai/intent-shap", json={"text": text}).json()
        self.assertEqual(body["intent"], "clarify")
        self.assertEqual(audit["intent"], "clarify")
        self.assertEqual(body["draft"]["shap"]["decision"]["final_intent"], body["intent"])
        self.assertEqual(audit["shap"]["decision"]["final_intent"], audit["intent"])
        decision = body["draft"]["shap"]["decision"]
        self.assertEqual(decision["u2_intent"], "expense")
        self.assertEqual(decision["u3_intent"], "clarify")
        self.assertEqual([s["stage"] for s in decision["steps"]],
                         ["threshold", "v4", "u1", "u2", "u3", "draft"])
        self.assertEqual(decision["steps"][-2]["rule"], "payer_not_verified")

    def test_open_150_regressions(self):
        path = Path(__file__).resolve().parents[1] / "research/intent-examples.csv"
        with path.open() as fp:
            rows = [r for r in csv.DictReader(fp) if r["split"] == "test"]
        self.assertEqual(len(rows), 150)
        present = bypassed = 0
        with frozen_v4_fx(date(2026, 12, 26)), TestClient(app) as client:
            for row in rows:
                with self.subTest(case=row["id"]):
                    response = client.post("/api/parse", json={"text": row["text"], "today": "2026-12-26"})
                    self.assertEqual(response.status_code, 200)
                    result = response.json()
                    draft = result["draft"]
                    self.assertIs(draft["requires_confirmation"], True)
                    self.assertIs(draft["transaction_written"], False)
                    self.assertEqual(draft["intent"], result["intent"])
                    explanation = draft["shap"]
                    if explanation is None:
                        self.assertIsNone(draft["model"])
                        bypassed += 1
                        continue
                    present += 1
                    decision = explanation["decision"]
                    self.assertEqual(decision["final_intent"], result["intent"])
                    self.assertEqual(decision["steps"][-1]["after"], result["intent"])
                    self.assertLessEqual(explanation["contrast"]["additive_error"], 1e-10)
                    margin = explanation["contrast"]
                    rebuilt = math.fsum([margin["expected_margin"], margin["remainder"],
                                        *[g["phi"] for g in margin["top_groups"]]])
                    self.assertAlmostEqual(rebuilt, margin["margin"], places=10)
        self.assertEqual(present + bypassed, 150)
        self.assertGreaterEqual(present, 140)

    def test_bypass_does_not_fabricate_shap(self):
        with TestClient(app) as client:
            for text in ("I want to buy a coat for Rp500000", "mau beli kaos 999 HKD"):
                with self.subTest(text=text):
                    response = client.post("/api/parse", json={"text": text, "today": "2026-12-30"})
                    self.assertEqual(response.status_code, 200)
                    draft = response.json()["draft"]
                    self.assertIsNone(draft["model"])
                    self.assertIsNone(draft["shap"])
                    standalone = client.post("/api/ai/intent-shap", json={"text": text})
                    self.assertEqual(standalone.status_code, 503)
                    self.assertNotIn("raw_argmax", standalone.text)

    def test_normalized_input_has_same_margin(self):
        a = explain_contrast("mau beli laptop 3jt")
        b = explain_contrast("mau\t  beli  laptop 3jt")
        self.assertEqual(a["decision"], b["decision"])
        self.assertEqual(a["contrast"], b["contrast"])

    def test_never_explain_sensitive_input(self):
        with patch("antive.ai.explain.contrast.e.class_explanations") as score:
            with self.assertRaises(ValueError):
                explain_contrast("OTP 123456")
            score.assert_not_called()


if __name__ == "__main__":
    unittest.main()
