"""Synthetic structure-only portable candidate fixture (not trained evidence)."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import app
from antive.ai import extract, web
from antive.ai.explain import antive_shap as shap
from antive.ai.ml import antive_intent as core
from research.v5.src import runtime
from research.v5.shap import audit_candidate


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class IsolatedCandidateTests(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.root = Path(td.name)
        self.runtime_path = self.root / runtime.RUNTIME_PATH
        self.runtime_path.parent.mkdir(parents=True)
        self.runtime_path.write_bytes(Path(runtime.__file__).read_bytes())
        self.model_rel = "synthetic_model.json"
        self.background_rel = "synthetic_background.json"
        self.model_path = self.root / self.model_rel
        self.background_path = self.root / self.background_rel
        self.manifest = self.root / "synthetic_manifest.json"
        # Deliberately tiny invented coefficients: a structure-test fixture,
        # not learned values or proof of any predictive quality.
        self.model = {
            "schema":"antive-id-v4.0", "labels":["clarify","expense","purchase"],
            "intercept":[0,0,2], "thresholds":{"purchase":0.55,"expense":0.55},
            "blocks":[{"vocab":{}}, {"vocab":{"mau":[1,0,0,1]}},
                      {"vocab":{}}, {"vocab":{}}, {"vocab":{}}],
        }
        self.model_path.write_text(json.dumps(self.model))
        self.background = {"model_sha256": _sha(self.model_path), "n": 1,
                           "means":[[],[0.25],[],[],[]]}
        self.background_path.write_text(json.dumps(self.background))
        self.write_manifest()

    def write_manifest(self):
        self.manifest_doc = {
            "candidate_id":"synthetic-structure-only-not-trained",
            "model_path":self.model_rel, "background_path":self.background_rel,
            "model_bytes":[self.model_rel,self.background_rel],
            "artifacts":[{"path":str(path.relative_to(self.root)),"sha256":_sha(path)}
                         for path in (self.runtime_path,self.model_path,self.background_path)],
        }
        self.manifest.write_text(json.dumps(self.manifest_doc))

    def parse(self, client, text):
        res = client.post("/api/parse", json={"text":text,"today":"2026-12-30"})
        self.assertEqual(res.status_code, 200)
        out = res.json()
        self.assertEqual(out["intent"], out["draft"]["intent"])
        self.assertIs(out["draft"]["transaction_written"], False)
        self.assertIs(out["draft"]["requires_confirmation"], True)
        return out["draft"]

    def test_http_candidate_exact_margin_and_one_call_then_restores_default(self):
        original_loader, original_explain, original_predict = core.load_model, shap.model, extract.predict_intent
        with TestClient(app) as client:
            before = self.parse(client, "Saya mau membeli buku Rp25000, bayar tunai.")
        self.assertEqual(before["model"], "V4")
        with runtime.evaluation_context(self.manifest, root=self.root) as same_app:
            self.assertIs(same_app, app)
            with (patch.object(extract,"predict_intent",wraps=extract.predict_intent) as predictor,
                  patch.object(extract,"parse",wraps=extract.parse) as parser,
                  TestClient(same_app) as client):
                out = self.parse(client, "Saya mau membeli buku Rp25000, bayar tunai.")
                self.assertEqual(out["model"], "V5")
                self.assertEqual(out["intent"],"purchase")
                self.assertEqual(predictor.call_count,1)
                self.assertEqual(parser.call_count,1)
                self.assertEqual(out["intent_source"],"V5+guards")
                sh = out["shap"]
                self.assertEqual(sh["model_sha256"], _sha(self.model_path))
                self.assertEqual(sh["background_rows"],1)
                self.assertEqual(sh["decision"]["final_intent"],out["intent"])
                self.assertAlmostEqual(sh["contrast"]["margin"],3.0,places=12)
                self.assertAlmostEqual(sh["contrast"]["expected_margin"],2.25,places=12)
                self.assertLessEqual(sh["contrast"]["additive_error"],1e-10)
                # Both bypass routes must preserve model=None; no hidden fake SHAP.
                for s in ("I want to buy a coat for Rp500000","mau beli kaos 999 HKD"):
                    bypass=self.parse(client,s)
                    self.assertIsNone(bypass["model"])
                    self.assertIsNone(bypass["shap"])
                self.assertEqual(predictor.call_count,1)
                self.assertEqual(parser.call_count,1)
        self.assertIs(core.load_model,original_loader)
        self.assertIs(shap.model,original_explain)
        self.assertIs(extract.predict_intent,original_predict)
        with TestClient(app) as client:
            after = self.parse(client, "Saya mau membeli buku Rp25000, bayar tunai.")
        self.assertEqual(before,after)

    def test_candidate_does_not_bypass_u3_guard_on_raw_expense(self):
        # Deliberately force expense raw score to exercise the real U3 veto.
        self.model["intercept"]=[0,4,0]
        self.model_path.write_text(json.dumps(self.model))
        self.background["model_sha256"]=_sha(self.model_path)
        self.background_path.write_text(json.dumps(self.background));self.write_manifest()
        with runtime.evaluation_context(self.manifest,root=self.root):
            with TestClient(app) as client:
                result=self.parse(client,"helm lunas lewat transfer sebesar 185 ribu")
                self.assertEqual(result["model"],"V5")
                self.assertEqual(result["shap"]["decision"]["raw_argmax"],"expense")
                self.assertEqual(result["shap"]["decision"]["u3_intent"],"clarify")
                self.assertEqual(result["shap"]["decision"]["final_intent"],"clarify")
                self.assertEqual(result["intent"],"clarify")

    def test_exact_tie_precedence_without_epsilon_and_v4_restored(self):
        original_decide=core.base.decide
        self.model["intercept"]=[0,4,4]
        self.model["thresholds"]={"purchase":0.45,"expense":0.45}
        self.model["blocks"][1]["vocab"]["mau"]=[1,0,0,0]
        self.model_path.write_text(json.dumps(self.model))
        self.background["model_sha256"]=_sha(self.model_path)
        self.background_path.write_text(json.dumps(self.background))
        self.write_manifest()
        with runtime.evaluation_context(self.manifest,root=self.root):
            with TestClient(app) as client:
                result=self.parse(client,"Saya mau membeli buku Rp25000, bayar tunai.")
                self.assertEqual(result["model"],"V5")
                self.assertEqual(result["shap"]["decision"]["raw_argmax"],"purchase")
                self.assertEqual(result["shap"]["decision"]["after_threshold"],"purchase")
                self.assertEqual(result["shap"]["contrast"]["target"],"purchase")
                self.assertEqual(result["shap"]["contrast"]["foil"],"expense")
                self.assertEqual(result["shap"]["contrast"]["margin"],0)
            self.assertEqual(core.base.decide([.4,.3,.4],self.model["thresholds"]),"clarify")
            self.assertEqual(runtime._raw_label([.5,.5,.5]),"clarify")
            self.assertEqual(runtime._raw_label([.1,.4500000000000001,.45]),"expense")
        self.assertIs(core.base.decide,original_decide)

    def test_audit_candidate_structural_harness_without_training(self):
        info=audit_candidate.candidate_info(self.manifest,root=self.root)
        self.assertEqual(info["candidate_id"],"synthetic-structure-only-not-trained")
        self.assertEqual(info["model_sha256"],_sha(self.model_path))
        self.assertEqual(info["total_model_bytes"],self.model_path.stat().st_size+self.background_path.stat().st_size)
        self.assertTrue(info["size_gate_pass"])
        with runtime.evaluation_context(self.manifest,root=self.root), TestClient(app) as client:
            http=audit_candidate.HttpAudit(client,info["model_sha256"])
            base="Saya mau membeli buku Rp25000, bayar tunai."
            pair=audit_candidate.pair_audit(http,"amount",base,"Saya mau membeli buku Rp35000, bayar tunai.")
            self.assertAlmostEqual(pair["abs_margin_delta"],0.0)
            self.assertEqual(pair["draft_base"],"purchase")
            self.assertEqual(http.n,2)
            deletion=audit_candidate.deletion_audit(base)
            self.assertIn(deletion["deleted_token"],base.split())
            timing,rows=audit_candidate.benchmark(http,[base],warmup=1,repeats=2)
            self.assertEqual(timing["predictor"]["n"],2)
            self.assertEqual(timing["local_http"]["n"],2)
            self.assertEqual(timing["warmup_excluded"],1)
            self.assertEqual(len(rows),2)
            self.assertEqual(http.n,5)
            self.assertLessEqual(http.max_error,1e-10)
        # Fixture evidence only; no model-quality claim or benchmark artifact.
        self.assertFalse((self.root/"candidate_audit.json").exists())

    def test_audit_candidate_fails_missing_manifest_before_output(self):
        output=self.root/"no-output-on-failure"
        with patch("sys.argv",["audit_candidate","--manifest",str(self.root/"absent.json"),
                               "--output-dir",str(output)]):
            with self.assertRaises(SystemExit) as exc:
                audit_candidate.main()
            self.assertEqual(exc.exception.code,2)
        self.assertFalse(output.exists())
        self.assertEqual(audit_candidate.nearest_rank([3,1,2,4],.75),3)

    def test_exception_restores_context(self):
        original = core.load_model
        with self.assertRaisesRegex(RuntimeError,"fixture error"):
            with runtime.evaluation_context(self.manifest,root=self.root):
                raise RuntimeError("fixture error")
        self.assertIs(core.load_model,original)
        with runtime.evaluation_context(self.manifest,root=self.root):
            self.assertIsNot(core.load_model,original)

    def test_nested_context_fails(self):
        with runtime.evaluation_context(self.manifest,root=self.root):
            with self.assertRaisesRegex(RuntimeError,"Concurrent"):
                with runtime.evaluation_context(self.manifest,root=self.root):
                    self.fail("second context must not be activated")

    def test_missing_manifest_fails_before_context_changes(self):
        original=core.load_model
        with self.assertRaisesRegex(ValueError,"manifest missing"):
            with runtime.evaluation_context(self.root/"absent.json",root=self.root):
                self.fail("missing candidate must never fallback to V4")
        self.assertIs(core.load_model,original)

    def test_mismatched_file_hash_fails(self):
        self.model_path.write_text(json.dumps({**self.model,"intercept":[1,0,0]}))
        with self.assertRaisesRegex(ValueError,"SHA-256 mismatch"):
            runtime.load_candidate(self.manifest,root=self.root)

    def test_background_alignment_and_tie_to_model(self):
        self.background["means"]=[[],[],[],[],[]]
        self.background_path.write_text(json.dumps(self.background));self.write_manifest()
        with self.assertRaisesRegex(ValueError,"alignment"):
            runtime.load_candidate(self.manifest,root=self.root)
        self.background["means"]=[[],[0.25],[],[],[]]
        self.background["model_sha256"]="0"*64
        self.background_path.write_text(json.dumps(self.background));self.write_manifest()
        with self.assertRaisesRegex(ValueError,"tied"):
            runtime.load_candidate(self.manifest,root=self.root)

    def test_manifest_no_unpinned_runtime_or_outside_paths(self):
        self.manifest_doc["artifacts"]=[a for a in self.manifest_doc["artifacts"] if a["path"]!=runtime.RUNTIME_PATH]
        self.manifest.write_text(json.dumps(self.manifest_doc))
        with self.assertRaisesRegex(ValueError,"pin the executing"):
            runtime.load_candidate(self.manifest,root=self.root)
        self.manifest_doc["artifacts"].append({"path":"../outside.json","sha256":"0"*64})
        self.manifest.write_text(json.dumps(self.manifest_doc))
        with self.assertRaisesRegex(ValueError,"inside repository"):
            runtime.load_candidate(self.manifest,root=self.root)

    def test_sensitive_not_scored_in_candidate(self):
        with runtime.evaluation_context(self.manifest,root=self.root):
            with patch.object(extract,"predict_intent",wraps=extract.predict_intent) as predictor, TestClient(app) as client:
                r=client.post("/api/parse",json={"text":"OTP 123456", "today":"2026-12-30"})
                self.assertEqual(r.status_code,422)
                self.assertNotIn("123456",r.text)
                predictor.assert_not_called()


if __name__ == "__main__":
    unittest.main()
