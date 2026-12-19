import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from antive.ai.explain.antive_shap import BACKGROUND
from antive.ai.ml.antive_intent import MODEL
from antive.ai.risk import ASSETS
from antive.ai.web import router
from antive.rag import RagSettings
from backend.app import create_app


class AiTestCase(unittest.TestCase):
    def setUp(self):
        settings = RagSettings("http://127.0.0.1:8092", "test")
        app = create_app(":memory:", rag_settings=settings)
        app.include_router(router)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def post(self, path, **body):
        response = self.client.post(path, json=body)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()


class IntentIntegrationTests(AiTestCase):
    def preview(self, text):
        result = self.post("/profiles/pekerja/parse", text=text)
        draft = result["draft"]
        self.assertEqual(result["intent"], draft["intent"])
        self.assertTrue(draft["requires_confirmation"])
        self.assertFalse(draft["transaction_written"])
        return draft

    @unittest.skipUnless(MODEL.is_file() and BACKGROUND.is_file(), "Install the local V4 and SHAP artifacts")
    def test_preview_with_intent_model_still_parses_rupiah(self):
        result = self.preview("Mau beli HP bekas 1,5jt")
        self.assertEqual(result["intent"], "purchase")
        self.assertEqual(result["price"], 1_500_000)
        self.assertEqual(result["model"], "V4")
        contrast = result["shap"]["contrast"]
        summed = sum(group["phi"] for group in contrast["top_groups"])
        self.assertAlmostEqual(contrast["expected_margin"] + summed + contrast["remainder"], contrast["margin"])

    @unittest.skipUnless(MODEL.is_file(), "Install the local V4 artifact")
    def test_explicit_purchase_under_promo_opens_purchase_preview(self):
        result = self.preview("Mau beli sepatu flash sale 275rb")
        self.assertEqual(result["intent"], "purchase")
        self.assertEqual(result["price"], 275_000)
        self.assertTrue(result["pressure"])

    @unittest.skipUnless(MODEL.is_file(), "Install the local V4 artifact")
    def test_model_keeps_manual_choice_for_mixed_purchase_and_expense(self):
        result = self.preview("Kemarin beli HP 1,5jt, sekarang mau beli casing 75rb")
        self.assertEqual(result["intent"], "clarify")
        self.assertIsNone(result["price"])
        self.assertEqual(result["item"], "")

    def test_enabled_model_asks_about_item_and_price_without_action(self):
        draft = self.preview("HP bekas 1,5jt")
        self.assertEqual(draft["intent"], "clarify")
        self.assertTrue(draft["question"])

    def test_missing_model_does_not_guess_expense(self):
        with patch("antive.ai.web.model", side_effect=FileNotFoundError), self.assertLogs("antive.ai.web"):
            draft = self.preview("HP bekas 1,5jt")
        self.assertEqual(draft["intent"], "clarify")
        self.assertIsNone(draft["model"])
        self.assertIsNone(draft["shap"])

    def test_sensitive_input_is_rejected_before_explanation(self):
        with patch("antive.ai.web._explanation") as explain, patch("antive.ai.web.model") as model:
            for route in ("/profiles/pekerja/parse", "/api/ai/intent-shap"):
                response = self.client.post(route, json={"text": "Mau beli baju, kode OTP 123456"})
                self.assertEqual(response.status_code, 422)
                self.assertNotIn("123456", response.text)
            explain.assert_not_called()
            model.assert_not_called()


class GuidanceTests(AiTestCase):
    offer = {"item": "Barang pribadi", "price": 275_000, "pressure": True}

    def evaluate(self, **offer):
        return self.post("/profiles/pekerja/checks/evaluate", **offer)

    def test_compare_never_waits_for_configured_model(self):
        with patch("antive.ai.web.request_question") as request:
            result = self.evaluate(**self.offer)
            request.assert_not_called()
        self.assertEqual(result["comparison"]["room"], 600_000)
        self.assertTrue(result["signals"]["pressure"])

    def test_question_and_verified_citation_use_only_selected_context(self):
        question = "Kalau promo berakhir, apakah kamu masih ingin membeli barang ini?"
        signals = self.evaluate(**self.offer)["signals"]
        with patch("antive.ai.web.request_question", return_value=question) as request:
            result = self.post("/guidance", **signals)
        request.assert_called_once()
        self.assertEqual(result["mode"], "rag")
        self.assertEqual(result["text"], question)
        self.assertEqual(result["source"]["id"], "pressure")
        self.assertNotIn(self.offer["item"], repr(request.call_args))
        self.assertNotIn(str(self.offer["price"]), repr(request.call_args))

    def test_timeout_or_made_up_amount_uses_template(self):
        signals = self.evaluate(**self.offer)["signals"]
        with patch("antive.ai.web.request_question", side_effect=TimeoutError):
            fallback = self.post("/guidance", **signals)
        self.assertEqual(fallback["mode"], "template")
        self.assertEqual(fallback["reason"], "provider_error")
        with patch("antive.ai.web.request_question", return_value="Kalau promo selesai, masih mau beli Rp50.000?"):
            result = self.post("/guidance", **signals)
        self.assertEqual(result["reason"], "invalid_question")
        self.assertEqual(result["text"], fallback["text"])

    def test_partial_installment_retrieves_ojk_while_engine_requests_missing_fields(self):
        check = self.evaluate(item="HP", price=1_500_000, installment={"payment": 200_000, "months": 6})
        with patch("antive.ai.web.request_question", side_effect=TimeoutError):
            result = self.post("/guidance", **check["signals"])
        self.assertEqual(result["source"]["id"], "installment_terms")
        plan = check["comparison"]["options"][2]
        self.assertIn("upfront", plan["missing"])
        self.assertNotIn("total", plan)

    def test_unrelated_search_has_no_evidence(self):
        result = self.post("/api/ai/search", text="siapa juara liga kemarin")
        self.assertEqual(result["status"], "abstain")
        self.assertEqual(result["citations"], [])


class ScenarioTests(AiTestCase):
    evidence = dict(planned=True, urgency=False, social_pressure=False,
                    compared=True, replacement=False, budgeted=True)

    def test_tree_shap_requires_opt_in(self):
        default = self.post("/api/ai/scenario", evidence=self.evidence)
        self.assertEqual(default["status"], "disabled")
        self.assertIsNone(default["score"])
        self.assertIsNone(default["shap"])

    @unittest.skipUnless((ASSETS / "portable.json").is_file(), "Install the local XGBoost demo artifact")
    def test_tree_shap_explains_demo_only(self):
        demo = self.post("/api/ai/scenario", evidence=self.evidence, experimental=True)
        self.assertTrue(demo["synthetic"])
        shap = demo["shap"]
        self.assertAlmostEqual(shap["base"] + sum(shap["values"].values()), shap["margin"], places=6)


if __name__ == "__main__":
    unittest.main()
