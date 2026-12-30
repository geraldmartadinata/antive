"""Python 3.11+, standard library; QA on known examples only."""
from pathlib import Path
from hashlib import sha256
import csv,json,sys,subprocess,unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from antive_intent import predict_intent,predict_v3,parse_amount

class CandidateQA(unittest.TestCase):
    def test_integrity(self):
        paths=(ROOT/'SHA256_RUNTIME.txt').read_text().splitlines()
        self.assertEqual(len(paths),9)
        for line in paths:
            digest,name=line.split("  ",1)
            self.assertEqual(sha256((ROOT/name).read_bytes()).hexdigest(),digest)

    def test_drafts(self):
        cases=[
            ("tadi gue patungan 120rb bertiga","clarify",None),
            ("barusan gue bayar bagian gue 40rb buat patungan makan","expense",40000),
            ("tadi gue udah bayar DP 500rb untuk sepatu lari 4 juta, sisanya nyicil","expense",None),
            ("tadi beli kopi, temen yg bayar 22k","clarify",None),
            ("tadi aku transfer 800k dari saldo gopay ke rekeningku","clarify",None),
            ("tadi gue bayar tiket dinas Rp650.000 pakai dana pribadi, nunggu reimburse","expense",None),
            ("reimburse 400rb tadi masuk","clarify",None),
            ("kemarin aku bayar paket data 85k tapi transaksinya gagal","clarify",None),
            ("aku makan bakso barusan enak banget, cuma 15 rb doang","expense",15000),
            ("tadi gue makan bakso 15rb tapi dibayarin temen","clarify",None),
            ("besok aku mau beli bakso 15 rb","purchase",15000),
            ("mau beli buku kuliah 85rb, bayar tunai","purchase",85000),
            ("aku beli iphone 18 pro max tadi cash 50 juta","expense",50000000),
            ("uang saku 2,5jt udah masuk dari bokap","clarify",None),
            ("tadi aku bayar kos 1,2jt","expense",1200000)]
        for text,label,value in cases:
            with self.subTest(text=text):
                r=predict_intent(text)
                self.assertEqual((r["intent"],r["amount_idr"]),(label,value))
                self.assertTrue(r["requires_confirmation"])
                self.assertFalse(r["transaction_written"])

    def test_cues(self):
        for text,evidence in [
            ("gue mau beli iphone 18 pro max 28 juta karena gengsi meski harus pinjol","karena gengsi"),
            ("gue mau beli iphone 18 pro max 28 juta buat mengganti HP kerja yang rusak, uangnya ada",None),
            ("aku mau beli sepatu 2jt karena ikut tren","ikut tren"),
            ("aku mau beli sepatu 2jt karena sol lama sudah rusak",None),
            ("Aku mau beli HP baru 16jt bukan karena gengsi tapi untuk kerja",None)]:
            with self.subTest(text=text):
                result=predict_intent(text)
                self.assertEqual(result["intent"],"purchase")
                self.assertEqual([v["evidence"] for v in result["explicit_cues"]],[evidence] if evidence else [])

    def test_amount(self):
        for phrase,n in [("ceban",10000),("goceng",5000),("dua puluh lima ribu",25000),
                 ("1,5jt",1500000),("27,5k",27500),("120rb bertiga",None),
                 ("2 kopi 25k satunya",None),("Rp150.000 + ongkir",None),
                 ("makan 15rb ongkir 5rb",None),("25rb/gelas",None),
                 ("1.500 jt",None),("tiga juta lima ratus ribu",None),
                 ("bayar DP 3jt",None),("USD 6500",None),("2 juta 500",None)]:
            with self.subTest(phrase=phrase): self.assertEqual(parse_amount(phrase),n)

    def test_invalid(self):
        for text in ["",None,False,{},["mau beli"],"a"*501]:
            self.assertEqual(predict_intent(text)["intent"],"clarify")
        with patch("antive_intent.load_model",side_effect=OSError("unavailable")):
            r=predict_intent("mau beli headset 165k")
            self.assertEqual(r["intent"],"clarify")
            self.assertFalse(r["model_ready"])

    def test_cli(self):
        for args,fn in [([],predict_intent),(["--baseline"],predict_v3)]:
            t="gue kemarin bayar ojol 28rb"
            raw=(json.dumps({"text":t})+"\n{bad}\n").encode()
            rows=subprocess.run([sys.executable,'-B',str(ROOT/'predict.py'),*args],input=raw,
                                stdout=subprocess.PIPE,check=True).stdout.splitlines()
            self.assertEqual(json.loads(rows[0]),fn(t))
            self.assertEqual(json.loads(rows[1])["error"],"invalid_request")

    def test_known_development(self):
        with (ROOT/'training'/'predictions_dev.csv').open(encoding="utf8") as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),466)
        for r in rows:
            self.assertEqual(predict_intent(r["text"])["intent"],r["candidate"])
            self.assertEqual(predict_v3(r["text"])["intent"],r["v3"])

    def test_legacy_regression_not_blind(self):
        with (ROOT/'tests'/'legacy_regression.csv').open(encoding="utf8") as f:
            rows=list(csv.DictReader(f))
        for fn,n in [(predict_v3,118),(predict_intent,147)]:
            self.assertEqual(sum(fn(x["text"])["intent"]==x["label"] for x in rows),n)

if __name__=="__main__": unittest.main()
