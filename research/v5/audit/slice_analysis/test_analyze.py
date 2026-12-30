"""Independent structural tests for slice audit, no model fitting."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from . import analyze as impl

def row(id_,gold,raw,threshold,http,*,fold=1,slice_="synthetic-case",guard=None):
    if guard is None:guard=threshold
    stages=dict(raw=raw,threshold=threshold,v4_guard=guard,u1=guard,u2=guard,u3=guard,
                extract=http,draft=http,http=http)
    return dict(id=id_,family_id=f"F-{id_}",gold=gold,slice=slice_,fold=fold,stages=stages,
                error_stage=None,fx_status="none",shap_present=True,shap_additivity_ok=True,
                shap_final_matches_http=True,rule_codes={})

class ReportTests(unittest.TestCase):
    def test_transition_trace_and_missing_stages(self):
        rows=[
            row("a","expense","expense","clarify","clarify"),
            row("b","purchase","clarify","clarify","purchase"),
            row("c","clarify","expense","expense","expense"),
            row("d","purchase",None,None,"clarify"),
            row("e","expense","expense","clarify","purchase",guard="expense"),
        ]
        self.assertEqual(impl.provenance(rows[0]),"threshold")
        self.assertIsNone(impl.provenance(rows[1]))
        self.assertEqual(impl.provenance(rows[2]),"raw")
        self.assertEqual(impl.provenance(rows[3]),"model_bypassed")
        self.assertEqual(impl.provenance(rows[4]),"extract")
        r=impl.analyze(rows)
        self.assertEqual(r["error_count"],4)
        self.assertEqual(r["stage_metrics"]["raw"]["missing"],1)
        self.assertEqual(r["stage_metrics"]["http"]["false_expense"],1)
        self.assertEqual(r["transitions"]["raw->threshold"]["correct_to_wrong"],2)
        self.assertEqual(r["transitions"]["threshold->v4_guard"]["wrong_to_correct"],1)
        self.assertEqual(r["transitions"]["u3->extract"]["correct_to_wrong"],1)
        self.assertEqual(len(r["review_sample"]),4)
        self.assertTrue(r["review_sample"][0]["false_expense"])

    def test_paired_identical_fold_assignment_required(self):
        a=[row("a","purchase","purchase","purchase","purchase"),row("b","clarify","expense","expense","expense")]
        b=[row("a","purchase","purchase","purchase","clarify"),row("b","clarify","clarify","clarify","clarify")]
        p=impl.paired(a,b)
        self.assertEqual(p["baseline_correct_to_candidate_wrong"],["a"])
        self.assertEqual(p["baseline_wrong_to_candidate_correct"],["b"])
        self.assertEqual(p["removed_wrong_expense"],["b"])
        b[1]["fold"]=2
        with self.assertRaisesRegex(ValueError,"same fold"):
            impl.paired(a,b)

    def test_hash_verified_fold_rejects_unknown_scope_gold_and_edit(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"outer_1.json"
            r=row("a","purchase","purchase","purchase","purchase")
            corpus={"a":{"id":"a","family_id":"F-a","gold":"purchase","slice":"synthetic-case"}}
            doc={"scope":impl.SCOPE,"identity":{"system":"B1","fold":1,"corpus_sha256":"test-fixture-only","plan_sha256":"test-fixture-plan","n_eval":1,"n_eval_families":1},"rows":[r]}
            def write():
                p.write_text(json.dumps(doc));p.with_suffix(".sha256").write_text(hashlib.sha256(p.read_bytes()).hexdigest()+"\n")
            def load():return impl.load_fold(p,"B1",1,corpus,expected_corpus="test-fixture-only",expected_plan="test-fixture-plan")
            write();self.assertEqual(load()[0][0]["id"],"a")
            p.write_text(p.read_text()+" ")
            with self.assertRaisesRegex(ValueError,"digest mismatch"):load()
            doc["scope"]="locked";write()
            with self.assertRaisesRegex(ValueError,"identity"):load()
            doc["scope"]=impl.SCOPE;r["gold"]="expense";write()
            with self.assertRaisesRegex(ValueError,"mismatched"):load()

    def test_quality_mismatch_not_dropped(self):
        r=row("a","expense","expense","expense","clarify")
        r["model_scored"]=True;r["shap_final_matches_http"]=False
        result=impl.analyze([r])
        self.assertEqual(result["shap_quality"]["final_mismatch_ids"],["a"])
        self.assertEqual(result["error_count"],1)

    def test_reject_unapproved_corpus(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"fake.csv";p.write_text("id,text,label\na,x,purchase\n")
            with self.assertRaisesRegex(ValueError,"frozen G1"):impl.load_corpus(p)
