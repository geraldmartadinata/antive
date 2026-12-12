import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from antive.guidance import PurchaseSignals, explanation, search_evidence
from antive.intent import predict_intent
from antive.rag import RagSettings, purchase_guidance


class IntentTests(unittest.TestCase):
    def test_uses_model_when_loaded(self):
        model = Mock()
        model.predict.return_value = "clarify"
        with patch("antive.intent.load_model", return_value=model):
            self.assertEqual(predict_intent("HP bekas 1,5jt"), "clarify")
        model.predict.assert_called_once_with("HP bekas 1,5jt", "expense")

    def test_clear_purchase_survives_unavailable_model(self):
        with patch("antive.intent.load_model", return_value=None):
            self.assertEqual(predict_intent("Mau beli sepatu flash sale 275rb"), "purchase")
            self.assertEqual(predict_intent(""), "clarify")


class GuidanceTests(unittest.TestCase):
    def setUp(self):
        self.settings = RagSettings("http://127.0.0.1:8092", "test")

    def test_installment_signals_select_ojk_template(self):
        response = purchase_guidance(PurchaseSignals(has_installment=True, missing_installment=True))
        self.assertEqual(response["mode"], "template")
        self.assertEqual(response["source"]["id"], "installment_terms")

    def test_generation_uses_confirmed_signals(self):
        question = "Apakah barang masih ingin kamu beli setelah promonya habis?"
        with patch("antive.rag.request_question", return_value=question) as provider:
            response = purchase_guidance(PurchaseSignals(pressure=True, bill_gap=True), self.settings)
        self.assertEqual(response["mode"], "rag")
        self.assertEqual(response["text"], question)
        self.assertEqual(response["source"]["id"], "pressure")
        self.assertTrue(provider.call_args.args[-1]["tagihan_terdampak"])

    def test_provider_timeout_and_numeric_answer_keep_template(self):
        signals = PurchaseSignals(pressure=True)
        with patch("antive.rag.request_question", side_effect=TimeoutError):
            self.assertEqual(purchase_guidance(signals, self.settings)["reason"], "provider_error")
        with patch("antive.rag.request_question", return_value="Apakah promo Rp50.000 masih menarik?"):
            self.assertEqual(purchase_guidance(signals, self.settings)["reason"], "invalid_question")

    def test_earlier_evaluator_can_still_construct_its_cases(self):
        case = SimpleNamespace(urgent=True, pressure=False)
        self.assertEqual(explanation(case, {"options": [{"purchase_gap": True}]})["context"], "urgent")
        self.assertEqual(search_evidence("siapa juara liga kemarin"), [])


if __name__ == "__main__":
    unittest.main()
