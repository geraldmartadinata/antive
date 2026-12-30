"""Pure numerical and provenance fixtures. No Antive corpus, classifier fit, or locked data."""
from copy import deepcopy
from hashlib import sha256
from math import log
from pathlib import Path
import json
import tempfile
import unittest

from research.v5.src.calibration import (
    LABELS, TIE_ORDER, calibrate_final, calibrate_fold, check_logits, choose_argmax, export_scaled_artifact,
    hash_groups, nll, paired_group_metrics, probabilities, probability_metrics,
    rebind_background, reliability_csv, risk_coverage_csv, scale_portable_artifact,
    select_thresholds, temperature_fit, threshold_prediction, validate_fold_rows, validate_plan, main,
)


def pure_rows():
    rows=[]
    for i,label in enumerate(LABELS):
        a=[-6.]*3; a[i]=6.
        b=[-6.]*3; b[(i+1)%3]=6.
        rows.extend([{"id":f"x{i}a","family_id":f"f{i}","gold":label,"logits":a},
                     {"id":f"x{i}b","family_id":f"f{i}","gold":label,"logits":b}])
    return rows


def fixture_plan():
    families=[f"g{i}" for i in range(5)]
    mapping={f"{group}:{label}":group for group in families for label in LABELS}
    def part(train,evaluation,fold):
        return {"fold":fold,"train_families":list(train),"eval_families":list(evaluation),
                "train_ids":[i for i,g in mapping.items() if g in train],
                "eval_ids":[i for i,g in mapping.items() if g in evaluation],
                "train_group_sha256":hash_groups(train),"heldout_group_sha256":hash_groups(evaluation)}
    outer=[]
    for k,group in enumerate(families,1):
        train=[g for g in families if g!=group]
        p=part(train,[group],k)
        p["inner"]=[part([g for g in train if g not in evals],evals,j)
                    for j,evals in enumerate((train[:1],train[1:2],train[2:]),1)]
        outer.append(p)
    plan={"schema":1,"seed":1216,"id_family":mapping,"outer":outer}
    plan_hash=sha256(json.dumps(plan,sort_keys=True).encode()).hexdigest()
    p=outer[0]
    def row(case_id,part,phase,inner_fold):
        label=case_id.split(":")[1]
        # Explicit historical column order; no generated text or actual model output.
        order=("clarify","expense","purchase")
        logits=[-5.]*3
        logits[order.index(label)]=5.
        if case_id.startswith("g2:"):
            logits=logits[1:]+logits[:1]
        return {"id":case_id,"family_id":mapping[case_id],"gold":label,"labels":list(order),"logits":logits,
                "system":"toy-LR","outer_fold":1,"inner_fold":inner_fold,"phase":phase,"config_id":"fixed",
                "fold_plan_sha256":plan_hash,"train_group_sha256":part["train_group_sha256"],
                "heldout_group_sha256":part["heldout_group_sha256"]}
    inner=[row(case_id,q,"inner_oof",q["fold"]) for q in p["inner"] for case_id in q["eval_ids"]]
    external=[row(case_id,p,"outer_eval",None) for case_id in p["eval_ids"]]
    return plan,plan_hash,inner,external


class CalibrationMathTests(unittest.TestCase):
    def test_logit_label_permutation_and_stable_softmax(self):
        self.assertEqual(check_logits([1,2,3],("clarify","expense","purchase")),(3.,2.,1.))
        probs=probabilities([1000.,999.,-1000.])
        self.assertAlmostEqual(sum(probs),1.)
        self.assertGreater(probs[0],probs[1])
        self.assertEqual(probs[2],0.)
        with self.assertRaises(ValueError):
            check_logits([0.,float("nan"),0.])
        with self.assertRaises(ValueError):
            check_logits([0.,0.,0.],("purchase","purchase","clarify"))

    def test_conservative_exact_tie_priority_and_no_epsilon(self):
        self.assertEqual(TIE_ORDER,("clarify","purchase","expense"))
        self.assertEqual(choose_argmax((1/3,1/3,1/3)),"clarify")
        self.assertEqual(choose_argmax((.49,.49,.02)),"purchase")
        self.assertEqual(choose_argmax((.02,.49,.49)),"clarify")
        self.assertEqual(choose_argmax((.49,.4900000000001,.0199999999999)),"expense")
        self.assertEqual(threshold_prediction((.5,.4,.1),.5,.5),"purchase")
        self.assertEqual(threshold_prediction((.5,.4,.1),.55,.55),"clarify")

    def test_metrics_analytic_uniform_and_bin_boundary(self):
        rows=[{"gold":label,"logits":[0.,0.,0.]} for label in LABELS]
        m=probability_metrics(rows)
        self.assertAlmostEqual(m["nll"],log(3))
        self.assertAlmostEqual(m["brier"],2/3)
        self.assertAlmostEqual(m["ece"],0.)
        self.assertEqual(m["reliability"][3]["n"],3)
        extreme=probability_metrics([{"gold":"purchase","logits":[1000.,-1000.,-1000.]}])
        self.assertEqual(extreme["reliability"][9]["n"],1)
        self.assertTrue(extreme["reliability"][9]["upper_inclusive"])
        self.assertEqual(extreme["reliability"][9]["mean_confidence"],1.)
        self.assertIsNone(extreme["reliability"][0]["mean_confidence"])

    def test_temperature_optimizes_fabricated_overconfidence(self):
        rows=pure_rows()
        result=temperature_fit(rows)
        self.assertGreater(result["temperature"],1.)
        self.assertLess(result["fit_nll"],nll(rows,1.))
        self.assertGreaterEqual(result["log_temperature"],-4)
        self.assertLessEqual(result["log_temperature"],4)
        flat=[{"gold":label,"logits":[0.,0.,0.]} for label in LABELS]
        self.assertEqual(temperature_fit(flat)["temperature"],1.)
        with self.assertRaises(ValueError):
            temperature_fit(rows[:2])

    def test_threshold_cost_tie_and_zero_coverage(self):
        rows=[{"gold":label,"logits":[0.,0.,0.]} for label in LABELS]
        result=select_thresholds(rows,1.)
        self.assertEqual(len(result["grid"]),100)
        chosen=result["selected"]
        self.assertEqual((chosen["purchase"],chosen["expense"]),(.95,.95))
        self.assertEqual(chosen["coverage"],0)
        self.assertIsNone(chosen["risk"])
        self.assertEqual(chosen["false_expense"],0)
        self.assertEqual(len(risk_coverage_csv(result["grid"]).splitlines()),101)

    def test_paired_seed_and_reliability_csv(self):
        rows=pure_rows()
        a=paired_group_metrics(rows,2.,.65,.75,replicates=50)
        b=paired_group_metrics(rows,2.,.65,.75,replicates=50)
        self.assertEqual(a,b)
        self.assertEqual(a["n_families"],3)
        self.assertEqual(a["seed"],1216)
        self.assertIsNotNone(a["metrics"]["brier"]["paired_delta_ci95"])
        self.assertEqual(len(reliability_csv(probability_metrics(rows),probability_metrics(rows,2.)).splitlines()),21)

    def test_scale_portable_and_rebind_background(self):
        raw={"schema":"antive-id-v4.0","labels":["clarify","expense","purchase"],"intercept":[1.,2.,3.],
             "blocks":[{"vocab":{"token":[2.,4.,6.,8.]}}]+[{"vocab":{}} for _ in range(4)]}
        scaled=scale_portable_artifact(raw,2.,{"expense":.55,"purchase":.7})
        self.assertEqual(scaled["intercept"],[.5,1.,1.5])
        self.assertEqual(scaled["blocks"][0]["vocab"]["token"],[2.,2.,3.,4.])
        self.assertEqual(raw["blocks"][0]["vocab"]["token"],[2.,4.,6.,8.])
        self.assertEqual(scaled["calibration"]["exact_tie_order"],list(TIE_ORDER))
        with self.assertRaises(ValueError):
            scale_portable_artifact({**raw,"schema":"wrong"},2.,{"expense":.55,"purchase":.7})
        with self.assertRaises(ValueError):
            scale_portable_artifact({**raw,"labels":["purchase","expense","clarify"]},2.,{"expense":.55,"purchase":.7})
        with self.assertRaises(ValueError):
            scale_portable_artifact(scaled,2.,{"expense":.55,"purchase":.7})
        bg={"n":12,"model_sha256":"a"*64,"means":[[.2],[],[],[],[]]}
        rebound=rebind_background(bg,"a"*64,"b"*64,scaled)
        self.assertEqual(rebound["model_sha256"],"b"*64)
        self.assertEqual(rebound["means"],bg["means"])
        with self.assertRaises(ValueError):
            rebind_background({**bg,"means":[[1.1],[],[],[],[]]},"a"*64,"b"*64,scaled)
        with self.assertRaises(ValueError):
            rebind_background(bg,"c"*64,"b"*64,scaled)
        with tempfile.TemporaryDirectory() as d:
            d=Path(d)
            model=d/"raw.json"; background=d/"raw_bg.json"
            model.write_text(json.dumps(raw))
            bg["model_sha256"]=sha256(model.read_bytes()).hexdigest()
            background.write_text(json.dumps(bg))
            info=export_scaled_artifact(model,background,d/"out",2.,{"expense":.55,"purchase":.7})
            new_model=d/"out/model_v5.json"
            new_bg=json.loads((d/"out/background_v5.json").read_bytes())
            self.assertEqual(new_bg["model_sha256"],sha256(new_model.read_bytes()).hexdigest())
            self.assertEqual(info,export_scaled_artifact(model,background,d/"out",2.,{"expense":.55,"purchase":.7}))
            with self.assertRaises(ValueError):
                export_scaled_artifact(model,background,d/"out",3.,{"expense":.55,"purchase":.7})


class ProvenanceTests(unittest.TestCase):
    def test_exact_group_plan_and_columns(self):
        p,h,i,o=fixture_plan()
        self.assertEqual(len(validate_plan(p)),5)
        a,b,c,s=validate_fold_rows(i,o,p,1,h)
        self.assertEqual((len(a),len(b),c,s),(12,3,"fixed","toy-LR"))
        bad=deepcopy(i)
        bad[0]["phase"]="outer_eval"
        with self.assertRaises(ValueError):
            validate_fold_rows(bad,o,p,1,h)
        bad=deepcopy(i)
        bad[0]["family_id"]=bad[-1]["family_id"]
        with self.assertRaises(ValueError):
            validate_fold_rows(bad,o,p,1,h)
        with self.assertRaises(ValueError):
            validate_fold_rows(i+[i[0]],o,p,1,h)
        with self.assertRaises(ValueError):
            validate_fold_rows(i,o,p,1,"0"*64)

    def test_outer_eval_mutation_does_not_change_fit(self):
        p,h,i,o=fixture_plan()
        a=calibrate_fold(i,o,p,1,h,replicates=25)
        changed=deepcopy(o)
        for row in changed:
            row["logits"]=row["logits"][1:]+row["logits"][:1]
        b=calibrate_fold(i,changed,p,1,h,replicates=25)
        self.assertEqual(a["temperature_fit_inner_only"],b["temperature_fit_inner_only"])
        self.assertEqual(a["threshold_fit_inner_only"],b["threshold_fit_inner_only"])
        self.assertNotEqual(a["outer_eval_probability"],b["outer_eval_probability"])

    def test_final_oof_has_complete_group_provenance(self):
        p,h,i,o=fixture_plan()
        final={"schema":1,"seed":1216,"id_family":p["id_family"],"folds":[
            {k:v for k,v in fold.items() if k!="inner"} for fold in p["outer"]]}
        digest=sha256(json.dumps(final,sort_keys=True).encode()).hexdigest()
        rows=[]
        for fold in final["folds"]:
            for case_id in fold["eval_ids"]:
                label=case_id.split(":")[1]
                logits=[-2.]*3;logits[LABELS.index(label)]=2.
                rows.append({"id":case_id,"family_id":final["id_family"][case_id],"gold":label,
                             "labels":list(LABELS),"logits":logits,"system":"toy-LR","outer_fold":None,
                             "inner_fold":fold["fold"],"phase":"final_oof","config_id":"selected",
                             "fold_plan_sha256":digest,"train_group_sha256":fold["train_group_sha256"],
                             "heldout_group_sha256":fold["heldout_group_sha256"]})
        result=calibrate_final(rows,final,digest)
        self.assertEqual(result["n_final_oof"],15)
        self.assertIn("training/tuning",result["note"])
        self.assertIsNone(result["outer_fold"])
        with self.assertRaises(ValueError):
            calibrate_final(rows[:-1],final,digest)

    def test_cli_checkpoint_exact_hash_resume_and_mutation_rejected(self):
        p,h,i,o=fixture_plan()
        with tempfile.TemporaryDirectory() as d:
            d=Path(d)
            plan=d/"plan.json"; inner=d/"inner.jsonl"; outer=d/"outer.jsonl"; output=d/"result.json"
            plan.write_text(json.dumps(p,sort_keys=True))
            self.assertEqual(sha256(plan.read_bytes()).hexdigest(),h)
            inner.write_text("\n".join(json.dumps(row) for row in i))
            outer.write_text("\n".join(json.dumps(row) for row in o))
            args=["--plan",str(plan),"--inner-oof",str(inner),"--outer-eval",str(outer),"--outer-fold","1","--output",str(output)]
            main(args)
            original=output.read_bytes()
            main(args)
            self.assertEqual(output.read_bytes(),original)
            inner.write_text(inner.read_text()+"\n")
            with self.assertRaisesRegex(ValueError,"Different calibration checkpoint"):
                main(args)

    def test_family_digest_and_overlap_validation(self):
        self.assertEqual(hash_groups(["b","a"]),sha256(b"a\nb\n").hexdigest())
        p,h,i,o=fixture_plan()
        bad=deepcopy(p)
        bad["outer"][0]["eval_families"].append(bad["outer"][0]["train_families"][0])
        with self.assertRaises(ValueError):
            validate_plan(bad)


if __name__=="__main__":
    unittest.main()
