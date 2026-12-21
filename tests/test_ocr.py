import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from antive.ocr import Line, parse_receipt
from app import app as hosted_app
from backend.app import create_app


def receipt(*rows):
    return parse_receipt([
        Line(text, x * 240, y * 24, 13, .95)
        for y, row in enumerate(rows)
        for x, text in enumerate((row,) if isinstance(row, str) else row)
    ])


class ReceiptTests(unittest.TestCase):
    def test_product_headings_and_spelling(self):
        for heading in ("Info Produk", "Nama Pduk", "Item Description", "Product", "Nama Barang"):
            with self.subTest(heading=heading):
                result = receipt(
                    (heading, "Qty", "Harga Satuan", "Total Harga"),
                    ("IHPONE 15 Pro 128GB", "1", "Rp7.980.000"),
                    "SCREEN 1:1 - Grey", "Berat: 300 g",
                    ("Total Tagihan", "Rp8.020.000"),
                )
                self.assertEqual(result["draft"], {"item": "iPhone 15 Pro 128GB SCREEN 1:1 - Grey", "price": 8_020_000})

    def test_skips_imeis_and_free_bags(self):
        result = receipt(
            ("Product", "Qty", "Sale Price"),
            ("Demo Phone Pro", "1", "3,249.000"),
            "256GB Silver",
            "IMEI/SN: ABC123X",
            ("Shopping bag untuk iPhone", "1", "0", "0"),
            ("Grand Total:", "3,199.000"),
        )
        self.assertEqual(result["draft"], {"item": "Demo Phone Pro 256GB Silver", "price": 3_199_000})

    def test_order_details_use_total_after_discounts(self):
        result = receipt(
            "Rincian Pesanan", "Toko Fiktif Official Store",
            ("Parfum Melati 50 ml …", "x1"), ("Rp750.000", "Rp620.000"),
            ("Subtotal Produk", "Rp620.000"), ("Voucher Digunakan", "-Rp160.000"),
            ("Total Pesanan:", "Rp460.000"),
        )
        self.assertEqual(result["draft"], {"item": "Parfum Melati 50 ml", "price": 460_000})

    def test_checkout_without_product_ignores_payment_choices_and_page_caption(self):
        result = receipt(
            "Checkout", ("Rp2.100.000", "x 1 bln"), ("Rp760.000", "x 3 bln"),
            "Rincian Pembayaran", ("Subtotal Pesanan", "Rp31.200.000"),
            ("Total Proteksi Produk", "Rp140.000"), ("Total Pembayaran", "Rp31.340.000"),
            "Total Koin Shopee Akan Didapatkan 500.000",
            "Invoice Pembelian iPhone Pro | PDF",
        )
        self.assertEqual(result["draft"], {"item": "", "price": 31_340_000})
        self.assertEqual(result["needs_confirmation"], ["item"])

    def test_foreign_total_requires_rupiah_confirmation(self):
        result = receipt(
            ("Item Description", "Unit Price", "Discount"), ("(RM)", "(RM)"),
            ("1 Demo Phone Pro + Care", "4899.00"),
            ("Net Paid", "4899.00"),
        )
        self.assertEqual(result["draft"], {"item": "Demo Phone Pro + Care", "price": None})
        self.assertEqual(result["price_reason"], "foreign_currency")

    def test_prioritizes_final_total_and_rejects_conflicting_totals(self):
        final = receipt("Total Pesanan Rp29.500.000", "Total Pembayaran", "IDR 27,224,500.00")
        self.assertEqual(final["draft"]["price"], 27_224_500)
        conflict = receipt("Total Pembayaran Rp5.000", "Total Pembayaran Rp7.000")
        self.assertEqual(conflict["needs_confirmation"], ["item", "price"])
        self.assertEqual(conflict["price_reason"], "ambiguous_total")
        self.assertIsNone(receipt("Rincian Pembayaran", "Subtotal Pesanan Rp15.000")["draft"]["price"])

    def test_low_confidence_name_requires_manual_input(self):
        result = parse_receipt([
            Line("Nama Produk", 10, 10, 10, .99),
            Line("Galaxy X", 10, 30, 10, .2),
            Line("Total Pembayaran Rp550.000", 10, 60, 10, .99),
        ])
        self.assertEqual(result["needs_confirmation"], ["item"])

    def test_api_drafts_without_saving(self):
        client = TestClient(create_app(":memory:", rag_settings=None))
        self.addCleanup(client.close)
        expected = receipt("Nama barang: Demo Phone", "Total Rp5.000.000")
        with patch("backend.receipts.read_receipt", return_value=expected) as recognize:
            headers = {"Content-Type": "image/jpeg"}
            forbidden = client.post("/api/ocr/parse", content=b"image", headers=headers)
            self.assertEqual(forbidden.status_code, 403)
            recognize.assert_not_called()
            response = client.post("/api/ocr/parse", content=b"image", headers={**headers, "X-Antive-OCR-Consent": "1"})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json(), expected)
        recognize.assert_called_once_with(b"image")
        self.assertEqual(client.get("/profiles/pekerja/checks").json(), [])
        self.assertEqual(response.headers["cache-control"], "no-store")
        self.assertEqual(client.post("/api/ocr/parse", content=b"plain text",
                                     headers={"X-Antive-OCR-Consent": "1"}).status_code, 415)

    def test_public_demo_allows_consented_ocr_but_blocks_profile_writes(self):
        with TestClient(hosted_app) as client, patch("backend.receipts.read_receipt", return_value={}) as read:
            headers = {"Content-Type": "image/png", "X-Antive-OCR-Consent": "1"}
            self.assertEqual(client.post("/api/ocr/parse", content=b"test", headers=headers).status_code, 200)
            read.assert_called_once_with(b"test")
            self.assertEqual(client.post("/profiles/pekerja/checks", json={"item": "Demo"}).status_code, 403)
