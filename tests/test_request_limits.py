"""Limits on what one request may ask for, and who may write to the local ledger."""
from datetime import date
from io import BytesIO
from time import monotonic
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image

from antive.ai.local import app as local_app
from antive.ocr import UnreadableImage, read_receipt
from app import app
from backend.app import MAX_BODY_BYTES, create_app, protect_local_ledger


class RequestLimitTests(TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_long_sentences_are_read_quickly(self):
        for word in ("niat", "rencana", "juga", "aku"):
            start = monotonic()
            response = self.client.post("/api/parse", json={"text": ("ragu hitung " + f"{word} " * 95)[:499], "today": "2026-12-29"})
            self.assertEqual(response.status_code, 200)
            self.assertLess(monotonic() - start, 5, word)

    def test_far_off_first_instalment_is_refused(self):
        def evaluate(first_due):
            return self.client.post("/profiles/mahasiswa/checks/evaluate", json={
                "item": "HP", "price": 100_000, "payment_method": "paylater",
                "installment": {"payment": 50_000, "months": 2, "upfront": 0, "first_due": first_due}})
        today = date.fromisoformat(self.client.get("/profiles/mahasiswa").json()["budget"]["today"])
        self.assertEqual(evaluate(today.replace(year=today.year + 1).isoformat()).status_code, 200)
        self.assertEqual(evaluate("9990-01-01").status_code, 422)

    def test_a_busy_receipt_reader_answers_at_once(self):
        import backend.receipts as receipts
        headers = {"content-type": "image/png", "x-antive-ocr-consent": "1"}
        taken = [receipts._places.acquire(blocking=False) for _ in range(4)]
        try:
            self.assertEqual(taken, [True] * 4)
            busy = self.client.post("/api/ocr/parse", content=b"x", headers=headers)
            self.assertEqual((busy.status_code, busy.headers["retry-after"]), (429, "10"))
        finally:
            for _ in taken:
                receipts._places.release()
        with patch("backend.receipts.read_receipt", side_effect=RuntimeError):
            for _ in range(6):  # A failed photo gives its place back.
                self.assertEqual(self.client.post("/api/ocr/parse", content=b"x", headers=headers).status_code, 503)

    def test_pages_cannot_be_framed_by_another_site(self):
        for path in ("/akun.html", "/health"):
            headers = self.client.get(path).headers
            self.assertIn("frame-ancestors 'none'", headers["content-security-policy"])
            self.assertEqual((headers["x-frame-options"], headers["x-content-type-options"]), ("DENY", "nosniff"))

    def test_writable_ledgers_answer_only_their_own_pages(self):
        for ledger in (local_app, protect_local_ledger(create_app(db_path=":memory:", rag_settings=None))):
            with TestClient(ledger) as client:
                def reset(**headers):
                    return client.post("/profiles/nobody/reset", headers={k.replace("_", "-"): v for k, v in headers.items()}).status_code
                self.assertEqual(client.get("/health", headers={"host": "evil.example"}).status_code, 400)
                self.assertEqual(reset(origin="https://evil.example"), 403)
                self.assertEqual(reset(origin="http://testserver:9999"), 403)  # another program on this computer
                self.assertEqual(reset(origin="null"), 403)
                self.assertEqual(reset(sec_fetch_site="cross-site"), 403)
                self.assertEqual(reset(origin="http://testserver"), 404)
                self.assertEqual(reset(), 404)  # scripts and tests send neither header

    def test_large_bodies_are_refused_with_or_without_a_length(self):
        big = b'{"text":"' + b"a" * MAX_BODY_BYTES + b'","today":"2026-12-29"}'
        self.assertEqual(self.client.post("/api/parse", content=big).status_code, 413)
        pieces = (big[start:start + 4096] for start in range(0, len(big), 4096))
        self.assertIn(self.client.post("/api/parse", content=pieces).status_code, (400, 413))

    def test_impossible_dates_are_an_input_error(self):
        for today in ("0001-01-01", "9999-12-31"):
            self.assertEqual(self.client.post("/api/parse", json={"text": "kemarin beli kopi 20 ribu", "today": today}).status_code, 422)

    def test_thin_strips_are_refused_before_the_reader_enlarges_them(self):
        for size in ((2000, 1), (1, 2000), (2400, 100)):
            data = BytesIO()
            Image.new("RGB", size, "white").save(data, "PNG")
            with patch("antive.ocr._reader", side_effect=AssertionError("must not reach the reader")), self.assertRaises(UnreadableImage):
                read_receipt(data.getvalue())
