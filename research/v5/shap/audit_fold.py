"""Development-only OOF HTTP replay; never read the locked set or fit models."""
import argparse
from collections import Counter, defaultdict
from contextlib import contextmanager
import csv
from datetime import date
from hashlib import sha256
import json
import math
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
from time import perf_counter_ns
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[3]
G1_CORPUS_SHA="dd23e638b6809d978b5cfb85a00129f8fd1bc29ce54024a8da05f806c894e878"
G1_COMMIT="710dc60a674f278e93ad538f01f9c7760bdea774"
V4_SHA="65cabdb553c9c162741453dcf3ae2f29c1e6fa25"
SYSTEMS=("B1","B2","L1","L2","L3")
LABELS=("purchase","expense","clarify")
STAGES=("raw","threshold","v4_guard","u1","u2","u3","extract","draft","http")
DAY=date(2026,12,30)
WARMUP="Saya mau membeli buku Rp25000, bayar tunai."


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def load_json(path):
    return json.loads(Path(path).read_bytes())


def jsonl(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def git(root,*args):
    return subprocess.check_output(["git","-C",str(root),*args],text=True).strip()


def validate_development(corpus,plan_path,fold_dir,system,fold,*,expected_corpus_sha=G1_CORPUS_SHA):
    from research.v5.src.calibration import validate_plan,check_logits,REQUIRED_OOF
    if digest(corpus)!=expected_corpus_sha:
        raise ValueError("Not the G1 frozen fictional corpus; locked input forbidden.")
    with Path(corpus).open(encoding="utf-8",newline="") as stream:
        reader=csv.DictReader(stream)
        if reader.fieldnames!=["id","text","label","sub_reason","family_id","source","author_type","slice","split"]:
            raise ValueError("Input is not the G1 intent corpus schema.")
        rows=list(reader)
    by_id={row["id"]:row for row in rows}
    if (len(by_id)!=len(rows) or any(row["author_type"]!="synthetic_ai" or row["label"] not in LABELS
                                     or row["split"] not in ("train","dev") for row in rows)):
        raise ValueError("Corpus duplicate, invalid labels, or non-synthetic provenance.")
    train={i:row for i,row in by_id.items() if row["split"]=="train"}
    plan=load_json(plan_path);plan_sha=digest(plan_path)
    reviewed=validate_plan(plan)
    if plan["id_family"]!={i:r["family_id"] for i,r in train.items()}:
        raise ValueError("Fold plan is not exactly train-only corpus IDs/families.")
    part,train_ids,eval_ids,train_families,eval_families,_=reviewed[fold]
    complete=load_json(fold_dir/"complete.json")
    identity=complete["identity"];files=complete["files"]
    if (identity.get("system")!=system or identity.get("fold")!=fold
            or identity.get("gate1_commit")!=G1_COMMIT or identity.get("corpus_sha256")!=expected_corpus_sha
            or identity.get("plan_sha256")!=plan_sha):
        raise ValueError("Outer fold checkpoint identity mismatch.")
    if not isinstance(files,dict) or "outer_eval.jsonl" not in files:
        raise ValueError("Incomplete selected outer fold checkpoint.")
    for name,sha in files.items():
        if Path(name).name!=name or not (fold_dir/name).is_file() or digest(fold_dir/name)!=sha:
            raise ValueError("Outer fold checkpoint artifact hash mismatch.")
    outer=jsonl(fold_dir/"outer_eval.jsonl");seen=set();configs=set()
    for row in outer:
        if (not REQUIRED_OOF<=set(row) or row["id"] not in eval_ids or row["id"] in seen
                or row["family_id"] not in eval_families or row["family_id"]!=train[row["id"]]["family_id"]
                or row["gold"]!=train[row["id"]]["label"] or row["system"]!=system
                or row["outer_fold"]!=fold or row["inner_fold"] is not None or row["phase"]!="outer_eval"
                or row["fold_plan_sha256"]!=plan_sha or row["train_group_sha256"]!=part["train_group_sha256"]
                or row["heldout_group_sha256"]!=part["heldout_group_sha256"]):
            raise ValueError("Outer evaluation membership, labels or digest mismatch.")
        check_logits(row["logits"],tuple(row["labels"]))
        seen.add(row["id"]);configs.add(row["config_id"])
    if seen!=eval_ids or len(configs)!=1 or set(row["gold"] for row in outer)!=set(LABELS):
        raise ValueError("Outer OOF coverage/configuration/classes incomplete.")
    cases=[{k:train[i][k] for k in ("id","text","label","family_id","slice")} for i in sorted(eval_ids)]
    evidence={"system":system,"fold":fold,"corpus_sha256":expected_corpus_sha,"plan_sha256":plan_sha,
              "checkpoint_sha256":digest(fold_dir/"complete.json"),"source_identity":identity,
              "config_id":next(iter(configs)),"n_train":len(train_ids),"n_eval":len(eval_ids),
              "n_train_families":len(train_families),"n_eval_families":len(eval_families)}
    return cases,outer,plan,evidence,files


def validate_calibration(fold_dir,scaled_dir,calibration_path,outer,plan,identity,files):
    from research.v5.src import calibration as cal
    report=load_json(calibration_path)
    marker_path=calibration_path.with_suffix(".export.json")
    marker=load_json(marker_path)
    if (marker["system"]!=identity["system"] or marker["outer_fold"]!=identity["fold"]
            or marker["source_checkpoint_sha256"]!=identity["checkpoint_sha256"]
            or marker["calibration_report_sha256"]!=digest(calibration_path)
            or marker["raw_files"]!=files or report["system"]!=identity["system"]
            or report["outer_fold"]!=identity["fold"] or report["config_id"]!=identity["config_id"]
            or report["input_sha256"]!={"fold_plan":identity["plan_sha256"],
                                      "inner_oof":files["inner_oof.jsonl"],"outer_eval":files["outer_eval.jsonl"]}):
        raise ValueError("A3 calibration completion marker mismatch.")
    inner=jsonl(fold_dir/"inner_oof.jsonl")
    _,valid,_,_=cal.validate_fold_rows(inner,outer,plan,identity["fold"],identity["plan_sha256"])
    t=report["temperature_fit_inner_only"]["temperature"]
    thresholds={key:report["threshold_fit_inner_only"]["selected"][key] for key in ("purchase","expense")}
    exp=load_json(scaled_dir/"calibration_export.json")
    model_path=scaled_dir/"model_v5.json";bg_path=scaled_dir/"background_v5.json"
    if (exp["temperature"]!=t or marker["temperature"]!=t or exp["thresholds"]!=thresholds
            or marker["thresholds"]!=thresholds or exp["raw_model_sha256"]!=files["model_raw.json"]
            or exp["raw_background_sha256"]!=files["background_raw.json"]
            or digest(model_path)!=exp["scaled_model_sha256"] or digest(bg_path)!=exp["scaled_background_sha256"]
            or exp["scaled_model_sha256"]!=marker["scaled_model_sha256"]
            or exp["scaled_background_sha256"]!=marker["scaled_background_sha256"]):
        raise ValueError("Scaled artifact is not the completed calibration export.")
    model=load_json(model_path)
    if model["thresholds"]!=thresholds or model["calibration"]["temperature"]!=t:
        raise ValueError("Scaled model thresholds or temperature mismatch.")
    expected={}
    predictions={row["id"]:row for row in report["outer_eval_predictions"]}
    if len(predictions)!=len(report["outer_eval_predictions"]) or set(predictions)!={r["id"] for r in valid}:
        raise ValueError("Calibration prediction IDs incomplete/duplicate.")
    for row in valid:
        p=cal.probabilities(row["logits"],t)
        raw=cal.choose_argmax(p);threshold=cal.threshold_prediction(p,thresholds["purchase"],thresholds["expense"])
        stored=predictions[row["id"]]
        if (stored["family_id"]!=row["family_id"] or stored["gold"]!=row["gold"]
                or stored["stages"]["calibrated_raw"]!=raw or stored["stages"]["threshold"]!=threshold
                or max(abs(a-b) for a,b in zip(p,stored["calibrated_probabilities"],strict=True))>1e-12):
            raise ValueError("Stored calibration predictions disagree with independent formula.")
        expected[row["id"]]={"raw":raw,"threshold":threshold,"raw_confidence":max(p)}
    return model_path,bg_path,expected,{"report_sha256":digest(calibration_path),"export_sha256":digest(marker_path),
            "temperature":t,"thresholds":thresholds,"model_sha256":digest(model_path),
            "background_sha256":digest(bg_path),"model_bytes":model_path.stat().st_size,
            "background_bytes":bg_path.stat().st_size}


def safe_code(value):
    return value if isinstance(value,str) and re.fullmatch(r"[a-zA-Z0-9_+:\-]{1,80}",value) else None


def observe_cases(app,cases,expected_model,expected,*,model_sha=None):
    from fastapi.testclient import TestClient
    from antive.ai import extract,currency_fx
    rows=[];predictor_ms=[];http_ms=[]
    def denied(*args,**kwargs):
        raise OSError("Network disabled in development fold replay.")
    with (patch("socket.socket.connect",denied),patch("socket.socket.connect_ex",denied),
          patch("socket.create_connection",denied),patch("socket.getaddrinfo",denied),
          patch.object(currency_fx,"reference_day",return_value=DAY),TestClient(app) as client):
        warm=client.post("/api/parse",json={"text":WARMUP,"today":DAY.isoformat()})
        if warm.status_code!=200 or warm.json()["draft"]["model"]!=expected_model:
            raise ValueError("Unrelated warmup did not exercise requested model.")
        for case in cases:
            trace={};counts=Counter()
            def observe(key,func):
                def called(text):
                    start=perf_counter_ns();value=func(text)
                    counts[key]+=1;trace[key]=value
                    if key=="predict":predictor_ms.append((perf_counter_ns()-start)/1e6)
                    return value
                return called
            with (patch.object(extract,"predict_intent",observe("predict",extract.predict_intent)),
                  patch.object(extract,"parse",observe("extract",extract.parse))):
                start=perf_counter_ns()
                response=client.post("/api/parse",json={"text":case["text"],"today":DAY.isoformat()})
                http_ms.append((perf_counter_ns()-start)/1e6)
            if response.status_code!=200:
                raise ValueError(f"HTTP {response.status_code} for open case {case['id']}")
            out=response.json();draft=out["draft"];pred=trace.get("predict");parsed=trace.get("extract")
            if (draft["intent"]!=out["intent"] or draft["requires_confirmation"] is not True
                    or draft["transaction_written"] is not False or any(v!=1 for v in counts.values())):
                raise ArithmeticError("Draft/trace invariant failed.")
            if pred is not None:
                if not pred["model_ready"] or parsed is None or draft["model"]!=expected_model:
                    raise ArithmeticError("Unexpected model or incomplete trace.")
            elif not (draft["fx_status"]=="clarify" or draft["language"]=="en") or draft["model"] is not None:
                raise ArithmeticError("Unexpected bypass; no model fallback accepted.")
            mapping=(("raw","raw_intent"),("threshold","threshold_intent"),("v4_guard","prior_intent"),
                     ("u1","u1_intent"),("u2","u2_intent"),("u3","intent"))
            stages={dst:pred[src] if pred is not None else None for dst,src in mapping}
            stages.update(extract=parsed["intent"] if parsed is not None else None,draft=draft["intent"],http=out["intent"])
            if any(v not in LABELS for v in stages.values() if v is not None):
                raise ArithmeticError("Unknown stage class.")
            sh=draft.get("shap");shap_ok=False;shap_matches=False;error=None;confidence=None
            if sh is not None:
                m=sh["contrast"];d=sh["decision"]
                rebuilt=math.fsum([m["expected_margin"],m["remainder"],*(g["phi"] for g in m["top_groups"])])
                errors=[abs(rebuilt-m["margin"]),abs(m["margin"]-m["reconstructed_margin"]),m["additive_error"]]
                shap_ok=all(math.isfinite(x) and 0<=x<=1e-10 for x in errors)
                error=max(errors) if all(math.isfinite(x) for x in errors) else None
                shap_matches=d["final_intent"]==out["intent"];confidence=d.get("raw_softmax")
                if model_sha is not None and sh.get("model_sha256")!=model_sha:
                    raise ArithmeticError("Candidate SHAP model SHA mismatch.")
            comparison=None
            if pred is not None and draft["fx_status"]=="none" and draft["language"]!="en":
                want=expected[case["id"]]
                comparison={"raw_match":stages["raw"]==want["raw"],"threshold_match":stages["threshold"]==want["threshold"],
                            "confidence_delta":abs(confidence-want["raw_confidence"]) if confidence is not None else None}
            rules={key:safe_code(pred.get(key) if pred else None) for key in ("v4_gate","u1_policy","u2_policy","u3_policy")}
            rules.update(extract=safe_code(parsed.get("intent_reason") if parsed else None),draft=safe_code(draft.get("reason")))
            wrong_at=None
            if out["intent"]!=case["label"]:
                wrong_at="bypass" if pred is None else "raw"
                previous=None
                for stage,value in stages.items():
                    if previous==case["label"] and value!=case["label"]:wrong_at=stage
                    previous=value
            rows.append({"id":case["id"],"family_id":case["family_id"],"gold":case["label"],"slice":case["slice"],
                         "stages":stages,"error_stage":wrong_at,"rule_codes":rules,"fx_status":draft["fx_status"],
                         "model_scored":pred is not None,"shap_present":sh is not None,"shap_additivity_ok":shap_ok,
                         "shap_final_matches_http":shap_matches,"shap_additive_error":error,"oof_compare":comparison})
    return {"rows":rows,"predictor_ms":predictor_ms,"http_ms":http_ms,
            "fx":{"reference_day":DAY.isoformat(),"as_of":currency_fx.AS_OF,"source_sha256":currency_fx.SOURCE_SHA256}}


def baseline_worker(baseline):
    sys.path.insert(0,str(baseline))
    if git(baseline,"rev-parse","HEAD")!=V4_SHA or git(baseline,"status","--porcelain","--untracked-files=no"):
        raise ValueError("Baseline must be exact clean frozen V4 checkout.")
    from app import app
    request=json.load(sys.stdin)
    print(json.dumps(observe_cases(app,request["cases"],"V4",request["expected"]),allow_nan=False))


def baseline_audit(baseline,cases,outer):
    from research.v5.src import calibration as cal
    expected={}
    for row in outer:
        logits=cal.check_logits(row["logits"],tuple(row["labels"]))
        p=cal.probabilities(logits)
        # Historical V4 ties canonical C/E/P, not new V5 exact tie rule.
        old_order=("clarify","expense","purchase")
        raw=max(old_order,key=lambda label:p[cal.POS[label]])
        expected[row["id"]]={"raw":raw,"threshold":row["threshold_prediction"],"raw_confidence":max(p)}
    child=subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve()),"--_baseline-worker",str(baseline)],
                         input=json.dumps({"cases":cases,"expected":expected}),text=True,capture_output=True,check=True)
    return json.loads(child.stdout)


def candidate_audit(cases,model,bg,expected,candidate_id):
    from research.v5.src import runtime
    # No persistent candidate manifest, no mutation of A1/A3 artifacts.
    with tempfile.TemporaryDirectory(prefix="antive-dev-fold-") as tmp:
        root=Path(tmp);files={}
        for name,src in (("model_v5.json",model),("background_v5.json",bg),
                         (runtime.RUNTIME_PATH,Path(runtime.__file__))):
            p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(src.read_bytes());files[name]=digest(p)
        manifest=root/"dev_manifest.json"
        manifest.write_text(json.dumps({"candidate_id":"dev-"+candidate_id,
           "model_path":"model_v5.json","background_path":"background_v5.json",
           "model_bytes":["model_v5.json","background_v5.json"],
           "artifacts":[{"path":name,"sha256":sha} for name,sha in files.items()]}))
        with runtime.evaluation_context(manifest,root=root) as app:
            return observe_cases(app,cases,"V5",expected,model_sha=files["model_v5.json"])


def aggregate(result,*,replicates=5000):
    from research.v5.src.eval_metrics import summarize,matrix,vectors
    rows=result["rows"]
    summary={stage:summarize(rows,stage,replicates) for stage in STAGES}
    transitions={}
    for before,after in zip(STAGES,STAGES[1:]):
        pairs=[r for r in rows if r["stages"][before] is not None and r["stages"][after] is not None]
        transitions[f"{before}->{after}"]={"n_comparable":len(pairs),
            "correct_to_wrong":sum(r["stages"][before]==r["gold"] and r["stages"][after]!=r["gold"] for r in pairs),
            "wrong_to_correct":sum(r["stages"][before]!=r["gold"] and r["stages"][after]==r["gold"] for r in pairs),
            "n_changed":sum(r["stages"][before]!=r["stages"][after] for r in pairs)}
    slices=defaultdict(list)
    for r in rows:slices[r["slice"]].append(r)
    checked=[r for r in rows if r["oof_compare"] is not None]
    model_rows=[r for r in rows if r["model_scored"]]
    drift=[r["id"] for r in checked if not (r["oof_compare"]["raw_match"] and r["oof_compare"]["threshold_match"])
           or r["oof_compare"]["confidence_delta"] is None or r["oof_compare"]["confidence_delta"]>1e-8]
    def timing(values):
        if not values:return {"n":0,"p95_ms":None}
        order=sorted(values)
        return {"n":len(values),"p50_ms":order[math.ceil(.5*len(order))-1],"p95_ms":order[math.ceil(.95*len(order))-1]}
    return {"stages":summary,"transitions":transitions,"slices_http":{
            key:{"n":len(group),**vectors(matrix(group,"http"))} for key,group in sorted(slices.items())},
            "error_stage_counts":dict(Counter(r["error_stage"] for r in rows if r["error_stage"])),
            "oof_parity":{"n_comparable":len(checked),"n_bypassed":len(rows)-len(model_rows),
              "n_fx_transformed":sum(r["model_scored"] and r["fx_status"]!="none" for r in rows),
              "drift_ids":drift,"max_confidence_delta":max((r["oof_compare"]["confidence_delta"] for r in checked
                if r["oof_compare"]["confidence_delta"] is not None),default=None)},
            "shap":{"n_model_scored":len(model_rows),"n_present":sum(r["shap_present"] for r in model_rows),
              "n_additive":sum(r["shap_additivity_ok"] for r in model_rows),
              "n_final_matches_http":sum(r["shap_final_matches_http"] for r in model_rows),
              "mismatch_ids":[r["id"] for r in model_rows if not(r["shap_additivity_ok"] and r["shap_final_matches_http"])],
              "max_additive_error":max((r["shap_additive_error"] for r in model_rows if r["shap_additive_error"] is not None),default=None)},
            "timings":{"predictor":timing(result["predictor_ms"]),"local_http":timing(result["http_ms"]),
                       "scope":"warm descriptive fold elapsed; not frozen-candidate release latency"},
            "fx":result["fx"]}


def save_checkpoint(output,identity,report):
    data=(json.dumps({"identity":identity,**report},indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    def atomic(path,content):
        path.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
            temp=Path(f.name);f.write(content)
        try:temp.replace(path)
        finally:temp.unlink(missing_ok=True)
    atomic(output,data);atomic(output.with_suffix(".sha256"),(sha256(data).hexdigest()+"\n").encode())


def main(argv=None):
    args0=sys.argv[1:] if argv is None else argv
    if args0 and args0[0]=="--_baseline-worker":
        baseline_worker(Path(args0[1]));return
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("corpus","plan","fold-dir","output"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--system",choices=SYSTEMS,required=True)
    p.add_argument("--outer-fold",type=int,choices=range(1,6),required=True)
    p.add_argument("--calibration",type=Path);p.add_argument("--scaled-dir",type=Path);p.add_argument("--baseline-root",type=Path)
    a=p.parse_args(args0)
    cases,outer,plan,identity,files=validate_development(a.corpus,a.plan,a.fold_dir,a.system,a.outer_fold)
    if a.system=="B1":
        if a.baseline_root is None or a.calibration is not None or a.scaled_dir is not None:p.error("B1 requires baseline-root only.")
        if git(a.baseline_root,"rev-parse","HEAD")!=V4_SHA or git(a.baseline_root,"status","--porcelain","--untracked-files=no"):
            p.error("Baseline checkout not exact/clean.")
        identity["baseline_commit"]=V4_SHA
    else:
        if a.calibration is None or a.scaled_dir is None or a.baseline_root is not None:p.error("Candidate requires calibration + scaled-dir.")
        model,bg,expected,details=validate_calibration(a.fold_dir,a.scaled_dir,a.calibration,outer,plan,identity,files)
        identity["calibration"]=details
    from research.v5.src import runtime,eval_metrics,calibration
    identity.update(evaluator_sha256=digest(__file__),runtime_sha256=digest(runtime.__file__),
                    metrics_sha256=digest(eval_metrics.__file__),calibration_script_sha256=digest(calibration.__file__),
                    source_commit=git(ROOT,"rev-parse","HEAD"),python=platform.python_version(),
                    common_code_sha256={p:digest(ROOT/p) for p in ("antive/ai/extract.py","antive/ai/drafts.py",
                    "antive/ai/currency_fx.py","antive/ai/english_drafts.py","antive/ai/explain/contrast.py","antive/ai/web.py")})
    marker=a.output.with_suffix(".sha256")
    if a.output.exists() or marker.exists():
        if not (a.output.is_file() and marker.is_file() and marker.read_text().strip()==digest(a.output)
                and load_json(a.output)["identity"]==identity):
            raise ValueError("Different or incomplete HTTP fold checkpoint; refuse overwrite.")
        print(f"{a.system}/outer_{a.outer_fold}: verified existing checkpoint");return
    result=(baseline_audit(a.baseline_root,cases,outer) if a.system=="B1" else
            candidate_audit(cases,model,bg,expected,f"{a.system}-{a.outer_fold}"))
    if len(result["rows"])!=len(cases) or {r["id"] for r in result["rows"]}!={c["id"] for c in cases}:
        raise ArithmeticError("Actual HTTP outer fold coverage mismatch.")
    aggregate_result=aggregate(result)
    save_checkpoint(a.output,identity,{"scope":"open G1 outer held-out families; development only",
                    "summary":aggregate_result,"rows":result["rows"]})
    m=aggregate_result["stages"]["http"]
    print(json.dumps({"system":a.system,"fold":a.outer_fold,"n":m["n"],"f1":m["macro_f1"],
                      "false_expense":m["false_expense"],"oof_parity":aggregate_result["oof_parity"],
                      "shap":aggregate_result["shap"]},indent=2))


if __name__=="__main__":main()
