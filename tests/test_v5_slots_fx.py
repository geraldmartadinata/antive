from datetime import date
import unittest
from fastapi.testclient import TestClient
from app import app
from antive.ai.currency_fx import inspect_fx
from research.fx_replay_reference import frozen_v4_fx

DAY=date(2026,12,20)

class DongTests(unittest.TestCase):
    def test_interjection_is_not_currency(self):
        examples={
            'mau beli jaket 250rb dong':250000,
            'mau beli tas 2 juta dong':2000000,
            'tolong hitung dong, mau beli charger 128rb cash':128000,
            'mau beli topi Rp145.000 cash dong ya':145000,
            'baterai 74rb masuk daftar beli minggu depan, hitung dong':74000,
        }
        with frozen_v4_fx(DAY), TestClient(app) as c:
            for s,p in examples.items():
                with self.subTest(s=s):
                    self.assertEqual(inspect_fx(s)['status'],'none')
                    d=c.post('/api/parse',json={'text':s,'today':DAY.isoformat()}).json()['draft']
                    self.assertEqual(d['price'],p)
                    self.assertTrue(d['requires_confirmation'])
                    self.assertFalse(d['transaction_written'])

    def test_vnd_and_ambiguous_bare_dong_still_fail_closed(self):
        for s in ('mau beli tas 50 dong','mau beli tas 50 dong Vietnam','mau beli tas 50 VND','mau beli tas VND 50',
                  'saldo Rp100rb, mau beli tas 50 dong','berapa dong Vietnam'):
            with self.subTest(s=s):
                self.assertEqual(inspect_fx(s,today=DAY)['status'],'clarify')

class ForeignItemTests(unittest.TestCase):
    def test_unsafe_foreign_price_preserves_only_explicit_item(self):
        samples={
            'mau beli jaket 50 dolar':'Jaket',
            'mau beli sandal $20':'Sandal',
            'mau beli tas 50 dong Vietnam':'Tas',
            'mau beli tas VND 50':'Tas',
            'mau beli tas USD 50 atau USD 60':'Tas',
            'mau beli tas USD 20 dan biaya Rp10rb':'Tas',
            'mau beli kemeja 50 dong':'Kemeja',
        }
        with frozen_v4_fx(DAY), TestClient(app) as c:
            for s,item in samples.items():
                with self.subTest(s=s):
                    d=c.post('/api/parse',json={'text':s,'today':DAY.isoformat()}).json()['draft']
                    self.assertEqual(d['item'],item)
                    self.assertIsNone(d['price'])
                    self.assertIsNone(d['fx_quote'])
                    self.assertEqual(d['intent'],'clarify')
                    self.assertTrue(d['requires_confirmation'])
                    self.assertFalse(d['transaction_written'])
        # Explicit USD with expired reference remains a price-less draft.
        with frozen_v4_fx(date(2026,12,27)), TestClient(app) as c:
            d=c.post('/api/parse',json={'text':'mau beli jaket USD 50','today':DAY.isoformat()}).json()['draft']
            self.assertEqual((d['item'],d['price'],d['fx_reason']),('Jaket',None,'reference_out_of_date'))
    def test_does_not_invent_item_from_non_personal_or_unknown(self):
        with frozen_v4_fx(DAY), TestClient(app) as c:
            for s in ('teman mau beli jaket 50 dolar','berapa 50 dolar','saya cek saldo 50 dolar',
                      'bukan mau beli jaket 50 dolar','mau beli $50'):
                with self.subTest(s=s):
                    d=c.post('/api/parse',json={'text':s,'today':DAY.isoformat()}).json()['draft']
                    self.assertEqual((d['item'],d['price']),('',None))
