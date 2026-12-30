from datetime import date
import unittest
from fastapi.testclient import TestClient
from app import app

DAY=date(2026,12,30)

class ItemTests(unittest.TestCase):
    def test_social_and_financing_prefix_not_part_of_item(self):
        cases={
           'Bgt tws baru 250rb tunai':('Tws baru',250000),
           'Racun tiktok nih, serum 129k':('Serum',129000),
           'pake paylater 6x buat laptop 7,5 juta gimana':('Laptop',7500000),
        }
        with TestClient(app) as c:
            for s,(i,p) in cases.items():
                with self.subTest(s=s):
                    d=c.post('/api/parse',json={'text':s,'today':DAY.isoformat()}).json()['draft']
                    self.assertEqual((d['item'],d['price']),(i,p))
                    self.assertFalse(d['transaction_written'])
                    self.assertTrue(d['requires_confirmation'])

    def test_prefix_does_not_promote_to_expense_or_create_item(self):
        with TestClient(app) as c:
            for s in ('racun tiktok nih','racun tiktok nih, 129k','bgt 250rb','pake paylater 6x buat 7,5 juta'):
                with self.subTest(s=s):
                    d=c.post('/api/parse',json={'text':s,'today':DAY.isoformat()}).json()['draft']
                    self.assertNotEqual(d['intent'],'expense')
                    # A legitimate unknown item is omitted, not a prefix/amount.
                    self.assertEqual(d['item'],'')
