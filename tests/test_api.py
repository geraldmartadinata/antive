from datetime import timedelta
import unittest
from unittest.mock import patch
from uuid import uuid4

try:
    from fastapi.testclient import TestClient
    from backend.app import create_app
except ImportError:  # backend requirements not installed
    TestClient = None

from antive.profiles import START


NEXT_INCOME = (START + timedelta(days=4)).isoformat()
HP = {"item": "HP bekas", "price": 1_500_000, "bucket": "flexible"}
PLAN = {"payment": 300_000, "months": 6, "first_due": (START + timedelta(days=14)).isoformat(), "upfront": 0}


@unittest.skipIf(TestClient is None, "Install backend/requirements.txt to run API tests")
class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(create_app(":memory:", rag_settings=None))
        self.addCleanup(self.client.close)

    def test_confirmed_draft_can_be_evaluated_and_saved_once(self):
        path = "/profiles/pekerja/checks"
        purchase = {"item": "Sepatu flash sale", "price": 275_000, "pressure": True}
        preview = self.client.post(path + "/evaluate", json=purchase).json()
        self.assertEqual((preview["item"], preview["comparison"]["price"]), ("Sepatu flash sale", 275_000))
        self.assertTrue(preview["comparison"]["options"][0]["fits"])
        self.assertEqual(self.client.get(path).json(), [])

        body = {**purchase, "request_id": str(uuid4())}
        first = self.client.post(path, json=body).json()
        retried = self.client.post(path, json=body).json()
        self.assertEqual(first["id"], retried["id"])
        self.assertEqual(self.client.post(path, json={**body, "price": 250_000}).status_code, 409)
        url = f"{path}/{first['id']}"
        self.client.post(url + "/decision", json={"action": "wait", "days": 4})
        self.assertEqual(self.client.get(url).json()["decision"]["until"], NEXT_INCOME)
        self.client.post("/profiles/pekerja/advance", json={"to": NEXT_INCOME})
        reopened = self.client.get(url).json()
        self.assertEqual((reopened["comparison"]["today"], reopened["price"]), (NEXT_INCOME, 275_000))
        self.assertEqual(len(self.client.get(path).json()), 1)

    def test_retrying_expense_leaves_balance_consistent(self):
        base = "/profiles/pekerja"
        body = {"item": "Buku", "amount": 25_000, "request_id": str(uuid4())}
        first = self.client.post(base + "/expenses", json=body).json()
        second = self.client.post(base + "/expenses", json=body).json()
        self.assertEqual(first["expense"], second["expense"])
        self.assertEqual(second["budget"]["balance"], 1_675_000)
        self.assertEqual(self.client.post(base + "/expenses", json={**body, "amount": 50_000}).status_code, 409)

    def test_pilot_through_the_api(self):
        c = self.client
        self.assertEqual(c.get("/profiles/pekerja/budget").json()["room"], 600_000)

        check = c.post("/profiles/pekerja/checks", json={**HP, "installment": PLAN}).json()
        cash, later, plan = check["comparison"]["options"]
        self.assertEqual(cash["purchase_gap"], 900_000)
        self.assertEqual(cash["bill_gaps"][0]["name"], "Uang kos")
        self.assertTrue(plan["fits"])
        self.assertTrue(check["signals"]["bill_gap"])

        guide = c.get(f"/profiles/pekerja/checks/{check['id']}/guidance").json()
        self.assertEqual(guide["mode"], "template")
        self.assertEqual(guide["source"]["id"], "installment_terms")

        c.post(f"/profiles/pekerja/checks/{check['id']}/decision", json={"action": "wait", "days": 4})
        c.post("/profiles/pekerja/advance", json={"to": NEXT_INCOME})
        c.post("/profiles/pekerja/expenses", json={"item": "Makan", "amount": 25_000})

        reopened = c.get(f"/profiles/pekerja/checks/{check['id']}").json()
        self.assertEqual(reopened["comparison"]["room"], 925_000)
        self.assertEqual(reopened["decision"]["until"], NEXT_INCOME)
        profile = c.get("/profiles/pekerja").json()
        self.assertEqual(profile["budget"]["balance"], 3_275_000)
        self.assertEqual(profile["budget"]["goal"]["saved"], 2_100_000)

    def test_student_round_two(self):
        c = self.client
        self.assertEqual(c.get("/profiles/mahasiswa/budget").json()["room"], 245_000)
        c.post("/profiles/mahasiswa/advance", json={"to": NEXT_INCOME})
        budget = c.post("/profiles/mahasiswa/expenses", json={"item": "Fotokopi", "amount": 25_000}).json()["budget"]
        self.assertEqual((budget["balance"], budget["room"]), (570_000, 275_000))

    def test_parse_flags_fields_to_confirm(self):
        from antive.ai.extract import fields_only
        text = "Mau beli HP bekas, cicilan 600k x 12 bulan"
        # Exercise real draft assembly from one controlled model prediction.
        prediction = {"intent": "purchase", "intent_reason": "ok", "slots": fields_only(text), "notes": []}
        with patch("antive.ai.web._parse", return_value=prediction) as classifier, patch("antive.ai.web._explanation", return_value=None):
            body = self.client.post("/profiles/pekerja/parse", json={"text": text}).json()
        classifier.assert_called_once_with(text)
        self.assertEqual(body["intent"], body["draft"]["intent"])
        self.assertEqual(body["intent"], "purchase")
        self.assertIn("price", body["needs_confirmation"])
        self.assertIn("installment.first_due", body["needs_confirmation"])

    def test_skip_counts_money_kept_and_is_final(self):
        c = self.client
        check = c.post("/profiles/pekerja/checks", json={**HP, "pressure": True}).json()
        result = c.post(f"/profiles/pekerja/checks/{check['id']}/decision", json={"action": "skip"}).json()
        self.assertEqual(result["summary"]["money_kept"], 1_500_000)
        again = c.post(f"/profiles/pekerja/checks/{check['id']}/decision", json={"action": "buy_cash"})
        self.assertEqual(again.status_code, 409)

    def test_buy_installment_adds_payments_as_bills(self):
        c = self.client
        check = c.post("/profiles/pekerja/checks", json={**HP, "installment": PLAN}).json()
        c.post(f"/profiles/pekerja/checks/{check['id']}/decision", json={"action": "buy_installment"})
        bills = c.get("/profiles/pekerja").json()["settings"]["obligations"]
        self.assertEqual(sum(row["name"].startswith("Cicilan HP bekas") for row in bills), 6)

    def test_buy_cash_logs_expense(self):
        c = self.client
        check = c.post("/profiles/pekerja/checks", json={"item": "Buku", "price": 120_000}).json()
        budget = c.post(f"/profiles/pekerja/checks/{check['id']}/decision", json={"action": "buy_cash"}).json()["budget"]
        self.assertEqual(budget["room"], 480_000)

    def test_rejects_bad_input(self):
        c = self.client
        self.assertEqual(c.post("/profiles/pekerja/checks", json={"item": "", "price": -1}).status_code, 422)
        self.assertEqual(c.post("/profiles/pekerja/advance", json={"to": "2026-01-01"}).status_code, 422)
        self.assertEqual(c.get("/profiles/tidak-ada").status_code, 404)
        self.assertEqual(c.post("/profiles/tidak-ada/expenses", json={"item": "x", "amount": 1}).status_code, 404)
        self.assertEqual(c.post("/guidance", json={"missing_installment": True}).status_code, 422)

    def test_settings_update_and_reset(self):
        c = self.client
        body = c.patch("/profiles/pekerja", json={"flex_limit": 500_000}).json()
        self.assertEqual(body["budget"]["room"], 250_000)
        self.assertEqual(c.post("/profiles/pekerja/reset").json()["budget"]["room"], 600_000)


if __name__ == "__main__":
    unittest.main()
