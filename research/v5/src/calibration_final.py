"""After coordinator D06 selection: verify final raw checkpoint and calibrate train OOF.

No candidate freeze, locked evaluation, architecture selection, or deployment.
The 150-row development set is descriptive only and is never passed to fit.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from research.v5.src import calibration as cal
from research.v5.src.calibration_checkpoint import digest
from research.v5.src.eval_metrics import LABELS, summarize
from research.v5.src import train as core

ROOT=Path(__file__).resolve().parents[3]
SELECTION_FILE="research/v5/configs/final_selection.json"
CORPUS_FILE="research/v5/data/intent_corpus.csv"
PROTOCOL_FILE="docs/ai/EVAL_PROTOCOL.md"
REQUIRED={"full_train_oof.jsonl","model_raw.json","background_raw.json","config.json","final_plan.json","dev_raw.jsonl"}


def read_exact_git(sha,path):
    return subprocess.check_output(["git","-C",str(ROOT),"show",f"{sha}:{path}"])


def verified_final(raw,selection_commit,selection_file=SELECTION_FILE):
    selection_file=Path(selection_file)
    if selection_file.is_absolute() or selection_file.parent != Path("research/v5/configs") or not re.fullmatch(r"final_selection(?:_fallback_[A-Z0-9]+)?\.json",selection_file.name):
        raise ValueError("Exact repository-relative D06 selection file required")
    selection_file=selection_file.as_posix()
    if not re.fullmatch("[0-9a-f]{40}",selection_commit):
        raise ValueError("Exact D06 selection SHA required")
    subprocess.run(["git","-C",str(ROOT),"merge-base","--is-ancestor",selection_commit,"HEAD"],check=True)
    selection_bytes=read_exact_git(selection_commit,selection_file)
    if (ROOT/selection_file).read_bytes()!=selection_bytes:
        raise ValueError("Selection file differs from approved D06 commit")
    selection=json.loads(selection_bytes)
    marker=json.loads((raw/"complete.json").read_bytes())
    identity,files=marker["identity"],marker["files"]
    if identity.get("phase")!="final_raw_full_refit" or set(files)!=REQUIRED:
        raise ValueError("Missing complete final raw refit checkpoint")
    if (identity.get("selection_commit")!=selection_commit or identity.get("selection_sha256")!=sha256(selection_bytes).hexdigest()
            or identity.get("system")!=selection["system"] or identity.get("C")!=selection["C"]):
        raise ValueError("Refit identity differs from D06")
    for name,checksum in files.items():
        if not re.fullmatch("[0-9a-f]{64}",checksum) or digest(raw/name)!=checksum:
            raise ValueError("Final raw member SHA mismatch")
    gate=selection["gate1_commit"]
    if identity.get("gate1_commit")!=gate:
        raise ValueError("Final raw Gate1 identity mismatch")
    for field,path in (("corpus_sha256",CORPUS_FILE),("protocol_sha256",PROTOCOL_FILE)):
        expected=selection[field]
        if identity.get(field)!=expected or sha256(read_exact_git(gate,path)).hexdigest()!=expected or digest(ROOT/path)!=expected:
            raise ValueError("Frozen Gate1 artifact changed")
    plan=json.loads((raw/"final_plan.json").read_bytes())
    plan_hash=digest(raw/"final_plan.json")
    if identity.get("final_plan_sha256")!=plan_hash:
        raise ValueError("Final plan hash mismatch")
    rows=core.load_rows(ROOT/CORPUS_FILE)
    train={r["id"]:r for r in rows if r["split"]=="train"}
    dev={r["id"]:r for r in rows if r["split"]=="dev"}
    if plan["id_family"]!={k:r["family_id"] for k,r in train.items()}:
        raise ValueError("Final plan does not match frozen train corpus")
    # Verify per-fold checkpoint markers remain exact before fitting T.
    combined=[]
    for k in range(1,6):
        folder=raw/f"crossfit_{k}"
        fc=json.loads((folder/"complete.json").read_bytes())
        fi=fc["identity"]
        if fi.get("phase")!="final_oof" or fi.get("fold")!=k or fi.get("system")!=selection["system"] or fi.get("C")!=selection["C"] or fi.get("selection_commit")!=selection_commit or fi.get("plan_sha256")!=plan_hash:
            raise ValueError("Final crossfit checkpoint identity mismatch")
        if set(fc["files"])!={"final_oof.jsonl","config.json"} or any(digest(folder/n)!=checksum for n,checksum in fc["files"].items()):
            raise ValueError("Final crossfit raw checkpoint member mismatch")
        fold_hash=digest(folder/"final_oof.jsonl")
        if identity["crossfit_fold_sha256"].get(str(k))!=fold_hash:
            raise ValueError("Final assembled OOF not bound to all crossfit fold hashes")
        combined.extend(json.loads(line) for line in (folder/"final_oof.jsonl").read_bytes().splitlines())
    whole_hash,oof=cal.load_oof(raw/"full_train_oof.jsonl")
    if whole_hash!=files["full_train_oof.jsonl"] or oof!=combined:
        raise ValueError("Assembled full-train OOF differs from exact crossfit rows")
    clean,config,system=cal.validate_final_oof(oof,plan,plan_hash)
    if any(r["gold"]!=train[r["id"]]["label"] for r in clean):
        raise ValueError("Final OOF label differs from frozen corpus")
    return selection,identity,files,plan_hash,dev


def evaluate_dev(path,dev,system,config_id,temperature,thresholds):
    raw_hash,rows=cal.load_oof(path)
    seen=set();clean=[]
    for row in rows:
        key=row["id"]
        if (key in seen or key not in dev or row["family_id"]!=dev[key]["family_id"] or row["gold"]!=dev[key]["label"]
                or row["phase"]!="dev_raw" or row["system"]!=system or row["config_id"]!=config_id):
            raise ValueError("Descriptive dev logits not from frozen dev split")
        seen.add(key)
        clean.append({"id":key,"family_id":row["family_id"],"gold":row["gold"],
                      "logits":cal.check_logits(row["logits"],tuple(row["labels"]))})
    if seen!=set(dev):
        raise ValueError("Dev descriptive coverage incomplete")
    clean.sort(key=lambda r:r["id"])
    predictions=[]
    for row in clean:
        b=cal.probabilities(row["logits"]);a=cal.probabilities(row["logits"],temperature)
        pred=cal.threshold_prediction(a,thresholds["purchase"],thresholds["expense"])
        predictions.append({"id":row["id"],"family_id":row["family_id"],"gold":row["gold"],
                            "stages":{"raw":cal.choose_argmax(b),"threshold":pred}})
    return {"n":len(clean),"families":len({r["family_id"] for r in clean}),"dev_raw_sha256":raw_hash,
            "hard_pre_guard":{stage:summarize(predictions,stage) for stage in ("raw","threshold")},
            "probability_before":cal.probability_metrics(clean),
            "probability_after":cal.probability_metrics(clean,temperature),
            "paired_family_ci":cal.paired_group_metrics(clean,temperature,thresholds["purchase"],thresholds["expense"]),
            "note":"Descriptive held-out synthetic development split only. No dev row enters final classifier fit, crossfit temperature or threshold choice. Not HTTP, locked, or real user performance."}


def run(raw,selection_commit,output,candidate,selection_file=SELECTION_FILE):
    selection,identity,files,plan_hash,dev=verified_final(raw,selection_commit,selection_file)
    if str(selection_file)!=SELECTION_FILE:
        original=(ROOT/"research/v5/results/final").resolve()
        if any(p.resolve()==original or original in p.resolve().parents for p in (output,candidate)):
            raise ValueError("Fallback must preserve original L1 results")
    output.mkdir(parents=True,exist_ok=True)
    final_cal=output/"full_train_calibration.json"
    cal.main(["--plan",str(raw/"final_plan.json"),"--final-oof",str(raw/"full_train_oof.jsonl"),"--output",str(final_cal)])
    report=json.loads(final_cal.read_bytes())
    t=report["temperature_fit_final_oof"]["temperature"]
    choice=report["threshold_fit_final_oof"]["selected"]
    thresholds={k:choice[k] for k in ("purchase","expense")}
    if report["input_sha256"]["final_oof"]!=files["full_train_oof.jsonl"] or report["fold_plan_sha256"]!=plan_hash:
        raise ValueError("Final calibration input source hash mismatch")
    export=cal.export_scaled_artifact(raw/"model_raw.json",raw/"background_raw.json",candidate,t,thresholds)
    if export["raw_model_sha256"]!=files["model_raw.json"] or export["raw_background_sha256"]!=files["background_raw.json"]:
        raise ValueError("Scaled model/background derives from different raw artifact")
    configured=json.loads((raw/"config.json").read_bytes())["config_id"]
    dev_report=evaluate_dev(raw/"dev_raw.jsonl",dev,selection["system"],configured,t,thresholds)
    report={"schema":1,"selection_commit":selection_commit,"selection":selection,
            "raw_identity":identity,"raw_files":files,"raw_complete_sha256":digest(raw/"complete.json"),
            "final_plan_sha256":plan_hash,"n_train_oof":report["n_final_oof"],
            "n_train_families":len(set(json.loads((raw/"final_plan.json").read_bytes())["id_family"].values())),
            "calibration_report_sha256":digest(final_cal),"temperature":t,"thresholds":thresholds,
            "raw_model_bytes":(raw/"model_raw.json").stat().st_size,
            "raw_background_bytes":(raw/"background_raw.json").stat().st_size,
            "export":export,"total_candidate_model_and_background_bytes":export["model_bytes"]+export["background_bytes"],
            "dev_descriptive":dev_report,"script_sha256":digest(Path(__file__)),
            "status":"development final fit calibrated, NOT candidate frozen, NOT locked evaluated, NOT deployed"}
    if report["total_candidate_model_and_background_bytes"]>=10_000_000:
        report["size_gate"]={"passed":False,"limit_bytes":10_000_000}
    else:report["size_gate"]={"passed":True,"limit_bytes":10_000_000}
    path=output/"final_export_report.json"
    raw_report=(json.dumps(report,indent=2,allow_nan=False)+"\n").encode()
    if path.exists() and path.read_bytes()!=raw_report:
        raise ValueError("Different final export report exists, preserve original")
    if not path.exists():cal.atomic_bytes(path,raw_report)
    return {"system":selection["system"],"C":selection["C"],"temperature":t,"thresholds":thresholds,
            "raw_model_sha256":export["raw_model_sha256"],"raw_background_sha256":export["raw_background_sha256"],
            "scaled_model_sha256":export["scaled_model_sha256"],"scaled_background_sha256":export["scaled_background_sha256"],
            "candidate_total_bytes":report["total_candidate_model_and_background_bytes"],
            "dev_raw_f1":dev_report["hard_pre_guard"]["raw"]["macro_f1"],"dev_threshold_f1":dev_report["hard_pre_guard"]["threshold"]["macro_f1"],
            "dev_false_expense_raw":dev_report["hard_pre_guard"]["raw"]["false_expense"],"dev_false_expense_threshold":dev_report["hard_pre_guard"]["threshold"]["false_expense"]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--raw",required=True,type=Path);p.add_argument("--selection-commit",required=True)
    p.add_argument("--selection-file",default=SELECTION_FILE)
    p.add_argument("--output",required=True,type=Path);p.add_argument("--candidate-dir",required=True,type=Path)
    a=p.parse_args()
    print(json.dumps(run(a.raw,a.selection_commit,a.output,a.candidate_dir,a.selection_file),ensure_ascii=False))


if __name__=="__main__":
    main()
