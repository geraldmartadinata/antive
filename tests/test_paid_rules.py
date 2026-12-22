"""The public site has no V4 weights, so clear past-purchase wording is read by rules."""
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from antive.ai.paid_rules import already_paid
from backend.app import create_app

PAID = (
    "tadi udah beli kopi 35rb", "tadi udah beli sepatu 275rb tunai", "tadi udah beli sepatu",
    "Tadi udah beli sepatu flash sale Rp275 ribu, bayar tunai", "udh beli kopi 35k td pagi",
    "beli kopi 35rb tadi pagi", "udah beli sepatu 500 ribu kemarin", "kemarin sudah bayar servis motor 180 ribu",
    "barusan bayar makan siang 25rb", "gue udah checkout baju 150rb", "baru aja beli tumbler 550rb",
    "sepatu 275rb udah aku bayar", "bayar kos 800 ribu kemarin", "sudah saya bayar listrik 200 ribu",
)
NOT_PAID = (
    "Mau beli sepatu flash sale Rp275 ribu, bayar tunai", "sepatu", "beli sepatu 275rb tunai",
    "beli sepatu baru 300 ribu tunai", "udah lama mau beli sepatu 500 ribu", "udah nabung buat beli hp 4 juta",
    "tadi lihat sepatu 275 ribu", "tadi ga jadi beli kopi 35rb", "kemarin batal beli sepatu 275rb",
    "bayarnya gagal, kopi 35rb", "temanku udah beli sepatu 275rb", "tadi dibeliin mama sepatu 275rb",
    "apa aku sudah bayar kopi 35rb?", "udah masuk keranjang sepatu 275rb", "sudah waktunya beli sepatu 275rb",
    "baru sadar belum bayar listrik 200rb", "ganti hp yang sudah rusak 3 juta",
    "sepatu lama sudah rusak tadi pagi, beli sepatu 275rb tunai", "tadi sepatu putus, beli baru 275rb tunai",
    "sudah cek harga, beli sepatu 275rb tunai", "HP Rp4 juta, cicilan",
)


class PaidRuleTests(unittest.TestCase):
    def test_clear_past_purchases(self):
        for text in PAID:
            with self.subTest(text=text):
                self.assertTrue(already_paid(text))

    def test_plans_failures_and_other_people_are_not_payments(self):
        for text in NOT_PAID:
            with self.subTest(text=text):
                self.assertFalse(already_paid(text))

    def test_public_site_flags_but_never_records_the_payment(self):
        with TestClient(create_app(":memory:", rag_settings=None)) as client:
            before = client.get("/profiles/pekerja/expenses").json()
            with patch("antive.ai.web.model", side_effect=FileNotFoundError), self.assertLogs("antive.ai.web"):
                paid = client.post("/profiles/pekerja/parse", json={"text": "tadi udah beli kopi 35rb"}).json()
                plan = client.post("/profiles/pekerja/parse", json={"text": "mau beli kopi 35rb"}).json()
            self.assertEqual((paid["intent"], paid["draft"]["price"]), ("expense", 35000))
            self.assertEqual(paid["draft"]["intent_source"], "rules")
            self.assertFalse(paid["draft"]["transaction_written"])
            self.assertEqual(plan["intent"], "clarify")
            self.assertEqual(client.get("/profiles/pekerja/expenses").json(), before)


if __name__ == "__main__":
    unittest.main()
