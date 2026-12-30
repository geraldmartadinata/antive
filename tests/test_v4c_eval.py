"""Synthetic-only structural and metric tests; never load human_val."""
import json
from pathlib import Path
import tempfile
import unittest

from research.v4c import evaluate_locked as e
from research.v4c.evaluate_development import private_dir,private_new,candidate_gates,DATASETS
from research.v4c.oof_http import native_decision,check_replay
from research.v4c.runtime import checked_model


def row(id,gold,pred):
    return {"id":id,"gold":gold,"family_id":None,"stages":{"http":pred}}


class V4cEvaluatorTest(unittest.TestCase):
    def test_unannotated_not_wrong_fill(self):
        slots=e.evaluate_slots(dict(item=None,price=15000,payment_method=None,months=None),
                              dict(item="Buku",price=13000,payment_method="cash",installment={"months":12}))
        self.assertEqual(slots["item"]["state"],"unannotated")
        self.assertEqual(slots["price"]["state"],"wrong_fill")
        r=e.slot_totals([{"slots":slots}],"item")
        self.assertEqual(r["n_annotated"],0)
        self.assertEqual(r["wrong_fill"],0)
        self.assertIsNone(r["accuracy"])
        self.assertIsNone(r["accuracy_ci95_wilson"])

    def test_optional_slots_and_development_columns(self):
        raw=b"id,text,label,split,family_id,price,payment_method,months\ns1,Saya ingin buku,purchase,human_dev,f1,,,\n"
        case=e.parse_cases(raw)[0]
        self.assertEqual(case["split"],"human_dev")
        self.assertEqual(case["slots"],dict.fromkeys(e.SLOT_NAMES))
        with self.assertRaises(ValueError):
            e.parse_cases(raw+raw.splitlines()[1]+b"\n")

    def test_stratified_pair_aggregates(self):
        a=[row("case-p","purchase","purchase"),row("case-e","expense","clarify"),
           row("case-c","clarify","clarify")]
        b=[row("case-p","purchase","clarify"),row("case-e","expense","expense"),
           row("case-c","clarify","clarify")]
        result=e.compare(a,b)
        self.assertEqual((result["improved"],result["worsened"],result["label_changed"]),(1,1,2))
        self.assertNotIn("case-",json.dumps(result))
        self.assertEqual(result["accuracy"]["delta"],0)
        self.assertEqual(result["bootstrap"]["unit"],"gold-stratified row")

    def test_native_tie_and_exact_threshold(self):
        self.assertEqual(native_decision([.5,.5,0],{"purchase":.7,"expense":.5}),"clarify")
        self.assertEqual(native_decision([.1,.55,.35],{"purchase":.7,"expense":.55}),"expense")
        x=row("s","expense","expense")
        self.assertEqual(check_replay(x,[.1,.55,.35],"expense","clarify",
                                      {"purchase":.7,"expense":.55}),"expense")
        with self.assertRaises(ArithmeticError):
            check_replay(x,[.1,.55,.35],"expense","clarify",{"purchase":.7,"expense":.56})
        with self.assertRaises(ValueError):
            check_replay(x,None,"expense","clarify",{"purchase":.7,"expense":.55})

    def test_one_shot_files_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p=private_dir(Path(d)/"private")
            receipt=p/"E0.started.json"
            private_new(receipt,{"completed":False})
            self.assertEqual(receipt.stat().st_mode&0o777,0o600)
            with self.assertRaises(FileExistsError):
                private_new(receipt,{"completed":True})
            out=p/"aggregate.json"
            e.atomic_write(out,{"x":1})
            with self.assertRaises(FileExistsError):
                e.atomic_write(out,{"x":2})
            self.assertEqual(json.loads(out.read_text()),{"x":1})

    def test_distinct_candidate_baseline_gates(self):
        m={"false_expense":0,"gold_non_expense":40,"macro_f1":.9}
        model={"metrics":{"http":m},"shap":{"n_model_scored":60,"present":60,
                    "additivity_ok":60,"final_label_matches":60},"artifacts":{"model_bytes":1},
                    "timings":{"predictor_cpu_warm":{"p95_ms":1}}}
        delta={"macro_f1":{"delta":.05,"ci95":[-.01,.1]},"expense_recall":{"delta":.1},
               "purchase_recall":{"delta":0},"clarify_recall":{"delta":0}}
        sets={name:{"E0":model,"candidate":model,"paired":delta} for name in DATASETS}
        self.assertTrue(candidate_gates(sets)["all_numeric_gates_pass"])
        pair={"v4c_minus_v4fix":delta}
        final=e.final_gates({"v4":model,"v4fix":model,"v4c":model},pair,True)
        self.assertFalse(final["checks"]["macro_f1_higher"])
        self.assertFalse(final["all_local_checks_pass"])
        self.assertEqual(final["improvement_wording"],"higher point estimate, uncertainty remains")


if __name__=="__main__":
    unittest.main()
