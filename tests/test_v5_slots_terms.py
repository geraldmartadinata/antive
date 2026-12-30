from datetime import date
import unittest 
from fastapi.testclient import TestClient
from app import app
from antive.ai.extract import fields_only

DAY=date(2026,12,30)

class TenorTests(unittest.TestCase):
    def test_explicit_year_terms_without_guessing_price_or_interest(self):
        cases={
          'mau beli HP 3jt, cicilan setahun':12,
          'mau beli laptop 5jt, tenor satu tahun':12,
          'mau beli HP 3jt, tenor setahun, garansi 2 tahun':12,
          'mau beli HP 3jt, tenor setahun atau 6x':None,
          'mau beli HP 3jt, tenor 6x atau setahun':None,
          'mau beli HP 3jt, cicil 6x, garansi setahun':6,
          'mau beli HP 3jt tunai, garansi setahun':None,
          'mau beli HP 3jt, bunga 3 persen setahun':None,
        }
        with TestClient(app) as c:
            for s,m in cases.items():
                with self.subTest(s=s):
                    d=c.post('/api/parse',json={'text':s,'today':DAY.isoformat()}).json()['draft']
                    self.assertEqual((d['installment'] or {}).get('months'),m)

    def test_explicit_payment_multiplier_vs_count_of_items(self):
        for s in ('mau beli HP 3jt, bayar 500rb x6','mau beli HP 3jt, bayar 500rb 6x'):
            with self.subTest(s=s):
                d=fields_only(s);self.assertEqual(d['term_months']['value'],6)
                self.assertEqual(d['price_idr']['value'],3000000)
                self.assertEqual(d['installment_idr']['value'],500000)
        for s in ('mau beli 6x 250rb','mau beli 6x sabun 250rb','mau beli baju 250rb x6'):
            with self.subTest(s=s):
                self.assertIsNone(fields_only(s)['term_months']['value'])
