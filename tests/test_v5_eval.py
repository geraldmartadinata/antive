"""Tests of locked-evaluator contract, using ONLY fictional development input."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from research.v5 import evaluate_locked as evaluator
from research.v5.evaluate_locked import ROOT, V4_SHA, evaluate_slots, read_cases, read_snapshot, checked_manifest, detached_checkout
from research.v5.src.eval_metrics import paired_delta, summarize, wilson


def row(key, gold, prediction, family=None):
    return {"id": key, "gold": gold, "family_id": family, "stages":{"http":prediction}}


class EvalMetricsTests(unittest.TestCase):
    def test_wilson_zero_not_zero_risk(self):
        self.assertAlmostEqual(wilson(0,80)[1], .0458, places=4)
        self.assertAlmostEqual(wilson(0,48)[1], .0741, places=4)
        self.assertIsNone(wilson(0,0))

    def test_fixed_label_macro_and_false_expense(self):
        rows = [row("p","purchase","expense"), row("e","expense","expense"), row("c","clarify","clarify")]
        result = summarize(rows,"http",100)
        self.assertEqual(result["confusion"], [[0,1,0],[0,1,0],[0,0,1]])
        self.assertAlmostEqual(result["macro_f1"], (0+2/3+1)/3)
        self.assertEqual(result["false_expense"],1)
        self.assertEqual(result["gold_non_expense"],2)
        self.assertEqual(result["per_class"]["purchase"]["recall"]["value"],0)

    def test_paired_determinism_and_family(self):
        rows = [row("p","purchase","purchase","f1"), row("e","expense","expense","f2"),
                row("c","clarify","clarify","f3")]
        x = paired_delta(rows,rows,100)
        self.assertEqual(x["macro_f1"]["ci95"], [0.,0.])
        self.assertEqual(x["bootstrap"]["unit"],"family_id")
        self.assertEqual(x,paired_delta(rows,rows,100))
        with self.assertRaises(ValueError):
            paired_delta(rows,list(reversed(rows)),100)

    def test_bypassed_stage_has_zero_denominator(self):
        r = summarize([row("x","purchase",None)],"http",50)
        self.assertEqual(r["n"],0)
        self.assertEqual(r["n_bypassed"],1)
        self.assertIsNone(r["macro_f1"])
        self.assertIsNone(r["macro_f1_ci95"])

    def test_slot_exact_empty_and_wrong_fill(self):
        expected = {"item":"PULPEN", "price":18000,"payment_method":None,"months":6}
        got = evaluate_slots(expected, {"item":"  pulpen ","price":17000,
                                        "payment_method":"cash","installment":{"months":None}})
        self.assertEqual([got[k]["state"] for k in expected],["correct","wrong_fill","wrong_fill","missing"])

    def test_invalid_duplicate_input(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"x.csv"
            p.write_text("id,text,label,item,price,payment_method,months,slice\na,Saya ingin buku,purchase,,,,,dev\na,Saya sudah beli buku,expense,,,,,dev\n")
            with self.assertRaises(ValueError):
                read_cases(p)

    def test_detached_checkout_excludes_untracked_importable_source(self):
        with tempfile.TemporaryDirectory() as d:
            repo = Path(d)/"repo"
            repo.mkdir()
            def git(*args):
                return subprocess.check_output(["git","-C",str(repo),*args],text=True,stderr=subprocess.DEVNULL).strip()
            git("init","-q")
            (repo/"tracked.py").write_text("x=1\n")
            git("add","tracked.py")
            git("-c","user.name=Eval fixture","-c","user.email=fixture@example.invalid","commit","-qm","fixture")
            sha=git("rev-parse","HEAD")
            (repo/"untracked.py").write_text("raise RuntimeError('untracked')\n")
            with detached_checkout(repo,sha) as clean:
                self.assertTrue((clean/"tracked.py").is_file())
                self.assertFalse((clean/"untracked.py").exists())

    def test_snapshot_preserves_exact_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"case.csv"
            original=(ROOT/"research/v5/src/eval_smoke.csv").read_bytes()
            f.write_bytes(original)
            digest,cases=read_snapshot(f)
            f.write_bytes(b"changed")
            self.assertEqual(digest,sha256(original).hexdigest())
            self.assertEqual(len(cases),6)

    def test_manifest_references_are_distinct_hashed_tracked_files(self):
        with tempfile.TemporaryDirectory() as d:
            repo=Path(d)
            def git(*args):
                return subprocess.check_output(["git","-C",str(repo),*args],text=True,stderr=subprocess.DEVNULL).strip()
            git("init","-q")
            (repo/"research/v5/src").mkdir(parents=True)
            (repo/"research/v5/configs").mkdir()
            files={"model.json":"{}","background.json":"[]","research/v5/src/runtime.py":"# synthetic manifest only\n"}
            for p,text in files.items():
                (repo/p).write_text(text)
            manifest={"candidate_id":"fixture","model_path":"model.json","background_path":"background.json",
                      "artifacts":[{"path":p,"sha256":sha256((repo/p).read_bytes()).hexdigest()} for p in files],
                      "model_bytes":["model.json","background.json"]}
            path=repo/"research/v5/configs/frozen_candidate.json"
            def commit_manifest():
                path.write_text(json.dumps(manifest))
                git("add",".")
                git("-c","user.name=Eval fixture","-c","user.email=fixture@example.invalid","commit","-qm","fixture")
            commit_manifest()
            self.assertEqual(checked_manifest(repo)["model_bytes"],4)
            manifest["background_path"]="model.json"
            commit_manifest()
            with self.assertRaisesRegex(ValueError,"distinct verified"):
                checked_manifest(repo)

    def test_missing_candidate_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,"Frozen V5 not available"):
                checked_manifest(Path(d))


class RealV4Smoke(unittest.TestCase):
    def test_input_mutation_during_actual_evaluation_keeps_original_digest(self):
        fixture=ROOT/"research/v5/src/eval_smoke.csv"
        original=fixture.read_bytes()
        real_run=evaluator.run_system
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/"synthetic.csv"
            output=Path(d)/"out.json"
            source.write_bytes(original)
            def run_and_mutate(root,system,cases,evaluator_source=None):
                source.write_bytes(b"intentionally changed during evaluation")
                return real_run(root,system,cases,evaluator_source)
            with patch.object(evaluator,"run_system",run_and_mutate):
                self.assertEqual(evaluator.main(["--input",str(source),"--systems","v4","--output",str(output)]),0)
            report=json.loads(output.read_bytes())
            self.assertEqual(report["input_sha256"],sha256(original).hexdigest())
            self.assertEqual(report["n"],6)

    def test_actual_asgi_through_frozen_checkout(self):
        fixture = ROOT/"research/v5/src/eval_smoke.csv"
        with tempfile.TemporaryDirectory() as d:
            output = Path(d)/"out.json"
            r = subprocess.run([sys.executable,"-B","-m","research.v5.evaluate_locked","--input",str(fixture),
                                "--systems","v4","--output",str(output)],cwd=ROOT,capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stderr)
            report = json.loads(output.read_bytes())
            v4 = report["systems"]["v4"]
            self.assertEqual(v4["commit"],V4_SHA)
            self.assertEqual(v4["fx"]["day"],"2026-12-30")
            self.assertEqual(v4["metrics"]["http"]["n"],6)
            cases = {row["id"]:row for row in v4["rows"]}
            for row_id,label in (("D1","purchase"),("D2","expense"),("D3","clarify")):
                self.assertEqual(cases[row_id]["stages"]["http"],label)
                self.assertTrue(cases[row_id]["model_scored"])
            self.assertEqual(cases["D5"]["fx_reason"],"reference_out_of_date")
            self.assertFalse(cases["D5"]["model_scored"])
            self.assertEqual(report["gates"]["status"],"not_applicable")
            for row in read_cases(fixture):
                self.assertNotIn(row["text"],output.read_text())


if __name__=="__main__":
    unittest.main()
