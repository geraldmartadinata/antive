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
