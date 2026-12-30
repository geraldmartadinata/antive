"""Development-only fold harness validation on fabricated tiny fixtures."""
import csv
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from research.v5.shap import audit_fold
from research.v5.src import calibration as cal

def write_json(path,value):
    path.write_text(json.dumps(value))

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

class FoldHarnessTests(unittest.TestCase):
    def setUp(self):
        td=tempfile.TemporaryDirectory();self.addCleanup(td.cleanup);self.root=Path(td.name)
        self.corpus=self.root/"corpus.csv";self.plan=self.root/"plan.json";self.fold_dir=self.root/"fold"
        self.fold_dir.mkdir()
        families=[f"f{fold}-{label}" for fold in range(5) for label in audit_fold.LABELS]
        mapping={f"row-{family}":family for family in families}
        by_label={f"row-{family}":family.split("-")[1] for family in families}
        with self.corpus.open("w",newline="") as fp:
            columns=["id","text","label","sub_reason","family_id","source","author_type","slice","split"]
            writer=csv.DictWriter(fp,fieldnames=columns);writer.writeheader()
            for id,family in mapping.items():
                writer.writerow({"id":id,"text":"mau beli buku Rp25rb","label":by_label[id],"sub_reason":"",
                    "family_id":family,"source":"toy-fixture","author_type":"synthetic_ai","slice":"toy","split":"train"})
        def part(k,train,held):
            return {"fold":k,"train_families":train,"eval_families":held,
                    "train_ids":[i for i,g in mapping.items() if g in train],
                    "eval_ids":[i for i,g in mapping.items() if g in held],
                    "train_group_sha256":cal.hash_groups(train),"heldout_group_sha256":cal.hash_groups(held)}
        outer=[]
        for k in range(5):
            held=families[3*k:3*k+3];train=[g for g in families if g not in held]
            f=part(k+1,train,held)
            f["inner"]=[part(j+1,[g for g in train if g not in evals],evals)
                        for j,evals in enumerate((train[:3],train[3:6],train[6:]))]
            outer.append(f)
        write_json(self.plan,{"schema":1,"seed":1216,"id_family":mapping,"outer":outer})
        f=outer[0];rows=[]
        for i in f["eval_ids"]:
            label=by_label[i]
            rows.append({"id":i,"family_id":mapping[i],"gold":label,"logits":[0,0,0],
                         "labels":["clarify","expense","purchase"],"system":"B1","outer_fold":1,"inner_fold":None,
                         "phase":"outer_eval","config_id":"B1","fold_plan_sha256":digest(self.plan),
                         "train_group_sha256":f["train_group_sha256"],"heldout_group_sha256":f["heldout_group_sha256"],
                         "prediction":"clarify","threshold_prediction":"clarify"})
        self.outer=self.fold_dir/"outer_eval.jsonl"
        self.outer.write_text("\n".join(json.dumps(r) for r in rows)+"\n")
        self.complete=self.fold_dir/"complete.json"
        self.rebuild_complete()

    def rebuild_complete(self):
        write_json(self.complete,{"identity":{"system":"B1","fold":1,"gate1_commit":audit_fold.G1_COMMIT,
            "corpus_sha256":digest(self.corpus),"plan_sha256":digest(self.plan)},
            "files":{"outer_eval.jsonl":digest(self.outer)}})

    def test_exact_outer_membership_and_frozen_input_gate(self):
        with self.assertRaisesRegex(ValueError,"Not the G1"):
            audit_fold.validate_development(self.corpus,self.plan,self.fold_dir,"B1",1)
        cases,outer,plan,ident,files=audit_fold.validate_development(self.corpus,self.plan,self.fold_dir,"B1",1,
                                                                      expected_corpus_sha=digest(self.corpus))
        self.assertEqual(len(cases),3);self.assertEqual(ident["n_train_families"],12)
        self.assertEqual({r["label"] for r in cases},set(audit_fold.LABELS))
        # Rehash a forged held-out identity: membership validator still rejects.
        rows=[json.loads(line) for line in self.outer.read_text().splitlines()]
        rows[0]["family_id"]="f1-purchase"
        self.outer.write_text("\n".join(json.dumps(r) for r in rows)+"\n");self.rebuild_complete()
        with self.assertRaisesRegex(ValueError,"membership"):
            audit_fold.validate_development(self.corpus,self.plan,self.fold_dir,"B1",1,
                                             expected_corpus_sha=digest(self.corpus))

    def test_hash_mismatch_and_checkpoint(self):
        self.outer.write_text(self.outer.read_text()+"\n")
        with self.assertRaisesRegex(ValueError,"hash mismatch"):
            audit_fold.validate_development(self.corpus,self.plan,self.fold_dir,"B1",1,
                                             expected_corpus_sha=digest(self.corpus))
        out=self.root/"report.json";audit_fold.save_checkpoint(out,{"fixture":True},{"rows":[]})
        self.assertEqual(out.with_suffix(".sha256").read_text().strip(),digest(out))

    def test_transition_counts_no_slot_gold_invented(self):
        rows=[]
        for i,lab in enumerate(audit_fold.LABELS):
            stage={key:lab for key in audit_fold.STAGES}
            if i==0:stage["http"]="clarify";stage["draft"]="clarify"
            rows.append({"id":str(i),"family_id":"family-"+str(i),"gold":lab,"slice":"toy",
                         "stages":stage,"error_stage":"draft" if i==0 else None,
                         "oof_compare":{"raw_match":True,"threshold_match":True,"confidence_delta":0},
                         "model_scored":True,"fx_status":"none","shap_present":True,"shap_additivity_ok":True,
                         "shap_final_matches_http":True,"shap_additive_error":0})
        report=audit_fold.aggregate({"rows":rows,"predictor_ms":[1,2,3],"http_ms":[4,5,6],"fx":{}},replicates=20)
        self.assertEqual(report["transitions"]["extract->draft"]["correct_to_wrong"],1)
        self.assertEqual(report["stages"]["http"]["n"],3)
        self.assertEqual(report["shap"]["n_final_matches_http"],3)
        self.assertNotIn("slots",report)

if __name__=="__main__":unittest.main()
