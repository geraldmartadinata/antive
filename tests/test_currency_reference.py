from datetime import date
from decimal import Decimal, ROUND_HALF_UP
import unittest
from antive.ai.currency_fx import inspect_fx
from research.fx_replay_reference import V4_FX_REFERENCE, frozen_v4_fx

class FXTest(unittest.TestCase):
    def setUp(self):
        self.enterContext(frozen_v4_fx(date(2026, 12, 20)))

    def _ok(self,s,code,amount,foreign):
        r=inspect_fx(s,today=date(2026,12,20)); self.assertEqual(r['status'],'ok',s)
        q=r['quote']; self.assertEqual(q['currency'],code); self.assertEqual(Decimal(q['amount']),Decimal(amount))
        self.assertEqual(q['idr'],int((Decimal('19717.36')*Decimal(amount)/Decimal(foreign)).quantize(1,rounding=ROUND_HALF_UP)))
        self.assertTrue(q['reference_only']); self.assertFalse(q['stale'])
        self.assertEqual(q['source_url'], V4_FX_REFERENCE['SOURCE_URL'])
        self.assertEqual(q['as_of'], V4_FX_REFERENCE['AS_OF'])
        self.assertTrue(s[r['start']:r['end']])
    def test_examples(self):
        for s,code,a,b in [
            ('i just bought a phone for 1000 usd','USD','1000','1.0704'),('mau beli HP 1,000 USD','USD','1000','1.0704'),
            ('beli headset US$29.99','USD','29.99','1.0704'),('kamera 500 dolar AS','USD','500','1.0704'),
            ('Phone €1.000,50','EUR','1000.50','1'),('EUR 1,000.75 paid for a phone','EUR','1000.75','1'),
            ('mau sepatu EUR19,95','EUR','19.95','1'),('ordered a book for 20 euros','EUR','20','1'),
            ('a concert ticket for £50','GBP','50','.83648'),('saya beli tiket 50 poundsterling','GBP','50','.83648'),('beli sepatu 12 GBP','GBP','12','.83648'),
            ('Mau beli kimono 15000 JPY','JPY','15000','172.87'),('A bento for 500 yen','JPY','500','172.87'),('Yen Jepang 1,000','JPY','1000','172.87'),
            ('beli teh 88 yuan','CNY','88','7.1757'),('earphone RMB 99.90','CNY','99.90','7.1757'),('Phone CNY 650','CNY','650','7.1757'),
            ('mau beli iPhone 16 seharga 1000 USD','USD','1000','1.0704'),('HP $100 USD','USD','100','1.0704'),('Ramen ¥600 JPY','JPY','600','172.87'),('A table for 50 USD.','USD','50','1.0704'),
            ('Headphones GBP\u00a01\u202f000,50','GBP','1000.50','.83648')]:
            with self.subTest(text=s):self._ok(s,code,a,b)
    def test_no_quote(self):
        for s in ('tas $100','kado ¥500','foo ￥30','x Rp15000 atau 25 USD','phone $50 or $40','phone 50 or 40 USD','price USD 1.234','phone 0.123 USD','phone £0','phone -30 USD','phone 30-40 USD','phone USD1e9','phone US$20k or 100','phone USD 12.3456','price USD 01,234','USD 120.2 JPY','iphone in CAD100','JPY 100.50','USD','100 juta untuk laptop, 400 USD','1.000,000.00 USD','budget 500 USD','cicilan 23 USD','USD 100 per bulan','1e3USD','EUR 9999999999999999999','phone 90 ABC or $100','¥ 50 EUR', 'budgetku cuma 300 USD buat beli hp', '500 USD is my budget for a phone', 'total my budget is only 500 USD for a laptop','40 Swiss francs','A$100', '30 DKK'):
            with self.subTest(text=s):
                r=inspect_fx(s);self.assertEqual(r['status'],'clarify',r);self.assertIsNone(r['quote'])
    def test_not_foreign(self):
        for s in ('sepatu 275 ribu','i paid 15000 rupiah',None,'Mau beli tas Rp250.000'):
            self.assertEqual(inspect_fx(s)['status'],'none')
    def test_stale(self):
        for d in (date(2027,1,11),date(2026,12,1)):
            r=inspect_fx('HP 10 USD',today=d)
            self.assertEqual((r['status'],r['reason'],r['quote']),('clarify','reference_out_of_date',None))
        self.assertFalse(inspect_fx('HP 10 USD',today=date(2026,12,25))['quote']['stale'])
if __name__=='__main__': unittest.main()
