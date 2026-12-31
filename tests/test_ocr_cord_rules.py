"""Independent fictional totals; no CORD receipt text or amounts."""
import unittest
from antive import ocr
def line(text,x=10,y=20):
    return ocr.Line(text,x,y,10,.99,30)
def payable(*rows):
    return ocr.parse_receipt(list(rows))["draft"]["price"]
class TotalRuleTests(unittest.TestCase):
    def test_explicit_labels_and_separators(self):
        for label in ("TOTAL .","TOTAL.","TOTAL BAYAR","JUMLAH PEMBAYARAN","GRANDTOTAL"):
            with self.subTest(label=label):
                self.assertEqual(payable(line(label),line("Rp42.000",160)),42000)
        self.assertEqual(payable(line("TOTAL PEMBAYARAN Rp."),line("42.000",160,35)),42000)
        self.assertIsNone(payable(line("TOTAL .50")))
    def test_distinct_label_cell_association(self):
        self.assertEqual(payable(line("2",2),line("Total",80),line("Rp42.000",160)),42000)
        self.assertIsNone(payable(line("Sub",2),line("Total",80),line("Rp42.000",160)))
        self.assertIsNone(payable(line("Item",2),line("Total",80),line("2",160)))
        self.assertIsNone(payable(line("bonus point total 2")))
    def test_middle_row_requires_positive_neutral_quantity(self):
        for prefix in ("Diskon", "Pajak", "Hemat", "Service", "Discount", "Tax",
                       "Saving", "Savings", "Service charge", "Other", "Rp2", "2.000"):
            with self.subTest(prefix=prefix):
                cells = (line(prefix,2),line("Total",80),line("5.000",160))
                self.assertIsNone(payable(*cells))
                self.assertEqual(payable(*cells,line("TOTAL 42.000",y=35)),42000)
        self.assertEqual(payable(line("2",2),line("Total",80),line("42.000",160)),42000)
        self.assertIsNone(payable(line("2",2),line("3",40),line("Total",80),line("42.000",160)))
    def test_dotted_label_short_bare_value_requires_evidence(self):
        for text in ("TOTAL. 3", "TOTAL . 99", "TOTAL. 999", "TOTAL. 3 CASH Rp50.000"):
            with self.subTest(text=text):
                self.assertIsNone(payable(line(text)))
        self.assertIsNone(payable(line("TOTAL."),line("3",160)))
        self.assertEqual(payable(line("TOTAL. Rp3")),3)
        self.assertEqual(payable(line("TOTAL: 3")),3)
        self.assertEqual(payable(line("TOTAL 3")),3)
        self.assertEqual(payable(line("TOTAL. 3.000")),3000)
    def test_payment_columns_not_payable_total(self):
        self.assertEqual(payable(line("TOTAL"),line("Rp42.000",100),line("Cash",200),line("Rp50.000",260)),42000)
        self.assertIsNone(payable(line("TOTAL CASH"),line("Rp50.000",160)))
        self.assertIsNone(payable(line("Tunai Rp50.000"),line("Kembalian Rp8.000",y=35)))
    def test_same_row_competing_payable_cells(self):
        for cells in (
            (line("TOTAL Rp42.000"),line("TOTAL Rp43.000",160)),
            (line("TOTAL"),line("Rp42.000",80),line("TOTAL",160),line("Rp43.000",240)),
            (line("TOTAL"),line("unreadable",80),line("TOTAL",160),line("Rp43.000",240)),
        ):
            with self.subTest(cells=cells):
                result=ocr.parse_receipt(list(cells))
                self.assertIsNone(result["draft"]["price"])
                self.assertEqual(result["price_reason"],"ambiguous_total")
        self.assertEqual(payable(line("TOTAL Rp42.000"),line("TOTAL Rp42.000",160)),42000)
        self.assertIsNone(payable(line("Sub",2),line("Total Rp42.000",80),line("Total Rp42.000",160)))
    def test_conflicting_totals_and_foreign_currency_still_abstain(self):
        self.assertIsNone(payable(line("TOTAL Rp42.000",y=20),line("TOTAL Rp43.000",y=35)))
        self.assertIsNone(payable(line("TOTAL USD 45")))
        self.assertIsNone(payable(line("TOTAL Rp12,500,75")))
        self.assertIsNone(payable(line("Subtotal Rp42.000"),line("Cash Rp50.000",y=35)))
if __name__=="__main__":unittest.main()
