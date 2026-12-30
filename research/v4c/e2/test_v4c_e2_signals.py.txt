"""General E2 cue contrasts, authored independently of human_val.
Cue tests never claim an intent from a single indicator.
"""
import math
import unittest
from collections import Counter
from antive.ai.ml import antive_intent
from antive.ai.ml.antive_intent.signals import colloquial_cues, event, features, gate
from antive.ai.ml.antive_intent.v3 import intent as v3

CASES={
    "colloquial_money_word":("makan ramen goban kemarin","makan ramen lima porsi kemarin"),
    "colloquial_spelling_spend":("aku bli sandal 90rb","aku pilih sandal 90rb"),
    "colloquial_service_past":("kemaren ngeprint 7 ribu","besok ngeprint 7 ribu"),
    "colloquial_cost_past":("semalam habis 35rb buat parkir","nanti habis 35rb buat parkir"),
    "colloquial_beneficiary_out":("kemarin bayarin les buat adik 100rb","kemarin dibayarin les sama adik 100rb"),
    "colloquial_other_payer":("ditraktir kakak makan 35rb","aku traktir kakak makan 35rb"),
    "colloquial_implicit_interest":("sepatu diskon, menarik 130rb","berapa harga sepatu 130rb"),
    "colloquial_saved_item":("sepatu masuk wishlist","sudah bayar sepatu di keranjang"),
    "colloquial_experience":("es krim 15rb enak banget","katanya es krim 15rb enak banget"),
    "colloquial_own_money_move":("kemarin isi saldo dompetku 300rb","kemarin isi bensin motor 40rb"),
    "colloquial_money_in":("hari ini gajian 2 juta","habis bayar sewa 2 juta"),
    "colloquial_unpaid_or_processing":("lagi bayar pesanan 80rb","udah bayar pesanan 80rb"),
    "colloquial_mixed_english":("gua just bought snack 40rb","I just bought snacks for 40 USD"),
    "colloquial_metaphoric_payoff":("latihan keras gue akhirnya terbayar","tagihan 110rb sudah terbayar"),
}

class FeatureContractTests(unittest.TestCase):
    def test_every_cue_has_positive_and_counterexample(self):
        self.assertEqual(set(colloquial_cues("")),set(CASES))
        for cue,(positive,negative) in CASES.items():
            with self.subTest(cue=cue):
                self.assertTrue(colloquial_cues(positive)[cue],positive)
                self.assertFalse(colloquial_cues(negative)[cue],negative)

    def test_old_keys_and_first_four_blocks_are_unchanged(self):
        texts=[x for pair in CASES.values() for x in pair]
        for text in texts:
            with self.subTest(text=text):
                b=features(text)
                self.assertEqual(len(b),5)
                self.assertEqual(tuple(b[:4]),tuple(v3.blocks(text)))
                on=sorted(k for k,v in event(text).items() if v)
                expected=Counter("event:"+k for k in on)
                expected.update("both:"+a+":"+c for i,a in enumerate(on) for c in on[i+1:])
                old=Counter({k:v for k,v in b[4].items() if "colloquial_" not in k})
                self.assertEqual(old,expected)
                # Gate receives the same legacy keys only; cues do not bypass safety.
                self.assertFalse(any(k.startswith("colloquial_") for k in event(text)))
                self.assertEqual(gate("clarify",event(text)),"clarify")

    def test_new_keys_have_no_effect_on_frozen_v4_scores(self):
        model=antive_intent.load_model()
        legacy_vocab=model["blocks"][4]["vocab"]
        self.assertFalse(any("colloquial_" in k for k in legacy_vocab))
        for text in [x for pair in CASES.values() for x in pair]:
            values=list(model["intercept"])
            legacy_flags=event(text)
            on=sorted(k for k,v in legacy_flags.items() if v)
            old=Counter("event:"+k for k in on)
            old.update("both:"+a+":"+b for i,a in enumerate(on) for b in on[i+1:])
            for counts,block in zip((*v3.blocks(text),old),model["blocks"],strict=True):
                vocab=block["vocab"]
                matches=[((1+math.log(n))*v[0],v) for key,n in counts.items() if (v:=vocab.get(key)) is not None]
                norm=math.sqrt(sum(x*x for x,v in matches))
                if norm:
                    for x,row in matches:
                        for j in range(3):
                            values[j]+=x*row[j+1]/norm
            exps=[math.exp(x-max(values)) for x in values]
            expected=[x/sum(exps) for x in exps]
            actual=antive_intent.scores(text,model)
            for a,b in zip(actual,expected):
                self.assertAlmostEqual(a,b,places=13)

    def test_cues_do_not_hard_label_unsafe_examples(self):
        for text in ("temen bayar jajanku 25rb tadi","besok mau jajan 15rb",
                     "top up saldo 75rb tadi","bayar masih pending 50rb"):
            with self.subTest(text=text):
                out=antive_intent.predict_intent(text)
                self.assertTrue(out["requires_confirmation"])
                self.assertFalse(out["transaction_written"])

if __name__=="__main__":
    unittest.main()
