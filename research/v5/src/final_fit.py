"""After D06 selection only: five restartable final crossfit folds, then raw refit.

The nested-development trainer remains byte-identical. This module never reads
locked data and never calibrates with dev/outer evaluation rows. A3 handles
final temperature/threshold and candidate manifest.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import subprocess

from research.v5.src import train as core
from research.v5.src.calibration import validate_final_oof


def make_final_plan(rows):
    plan=core.make_fold_plan(rows)
    return {"schema":1,"seed":core.SEED,"id_family":plan["id_family"],
            "folds":[{k:v for k,v in p.items() if k!="inner"} for p in plan["outer"]]}


def verify_selection(path,commit,system,C):
    if len(commit)!=40 or any(c not in "0123456789abcdef" for c in commit):
        raise ValueError("Full D06 selection commit required")
    if system not in core.SYSTEMS or C not in core.C_GRID:
        raise ValueError("Architecture/C must be D06-approved candidates")
    rel=path.resolve().relative_to(core.ROOT.resolve()).as_posix()
    subprocess.run(["git","merge-base","--is-ancestor",commit,"HEAD"],cwd=core.ROOT,check=True)
    current=path.read_bytes()
    frozen=subprocess.check_output(["git","show",f"{commit}:{rel}"],cwd=core.ROOT)
    if current!=frozen:
        raise ValueError("D06 selection file differs from approved commit")
    rec=json.loads(current)
    if rec.get("system")!=system or rec.get("C")!=C:
        raise ValueError("CLI model differs from D06 selection")
    return {"selection_commit":commit,"selection_sha256":core.digest(current),"system":system,"C":C}


def fold_identity(identity,plan_sha,part):
    return {**identity,"phase":"final_oof","fold":part["fold"],"plan_sha256":plan_sha,
            "train_group_sha256":part["train_group_sha256"],"heldout_group_sha256":part["heldout_group_sha256"]}


def verify_rows(rows,part,system,C,plan_sha,by_id):
    seen=set()
    for row in rows:
        if row["id"] in seen or row["id"] not in set(part["eval_ids"]) or row["family_id"]!=by_id[row["id"]]["family_id"] or row["gold"]!=by_id[row["id"]]["label"] or row["system"]!=system or row["config_id"]!=f"{system}-C{C:g}" or row["phase"]!="final_oof" or row["outer_fold"] is not None or row["inner_fold"]!=part["fold"] or row["fold_plan_sha256"]!=plan_sha or row["train_group_sha256"]!=part["train_group_sha256"] or row["heldout_group_sha256"]!=part["heldout_group_sha256"] or row["labels"]!=list(core.LABELS):
            raise ValueError("Invalid final crossfit row")
        seen.add(row["id"])
    if seen!=set(part["eval_ids"]):raise ValueError("Final crossfit fold coverage incomplete")


def run_fold(system,C,part,by_id,plan_sha,out,identity):
    folder=out/f"crossfit_{part['fold']}"
    check=fold_identity(identity,plan_sha,part)
    if core._check_checkpoint(folder,check):
        print(f"Verified existing final crossfit_{part['fold']}",flush=True)
        return
    kind,blocks=core.SYSTEMS[system]
    tr=core.rows_for(part["train_ids"],by_id);te=core.rows_for(part["eval_ids"],by_id)
    ff=core.fit_features([r["text"] for r in tr],[r["text"] for r in te],blocks)
    model=core.fit_linear(ff,[r["label"] for r in tr],C=C,kind=kind)
    logits=core.predict_logits(model,ff.matrix("valid"))
    rows=core.oof_rows(te,logits,system,None,part["fold"],"final_oof",f"{system}-C{C:g}",plan_sha,part)
    verify_rows(rows,part,system,C,plan_sha,by_id)
    core.atomic_jsonl(folder/"final_oof.jsonl",rows)
    core.atomic_json(folder/"config.json",{"identity":check,"n":len(rows),"checkpoint":"crossfit logits only; fold models not release weights"})
    core._complete(folder,check,["final_oof.jsonl","config.json"])
    print(f"Finished final crossfit_{part['fold']} n={len(rows)}",flush=True)


def assemble(system,C,plan,plan_sha,rows,dev,out,identity):
    by_id={r["id"]:r for r in rows};oof=[];fold_hashes={}
    for part in plan["folds"]:
        folder=out/f"crossfit_{part['fold']}"
        check=fold_identity(identity,plan_sha,part)
        if not core._check_checkpoint(folder,check):raise ValueError(f"Missing verified final fold {part['fold']}")
        data=(folder/"final_oof.jsonl").read_bytes()
        part_rows=[json.loads(line) for line in data.splitlines()]
        verify_rows(part_rows,part,system,C,plan_sha,by_id)
        oof.extend(part_rows)
        fold_hashes[str(part["fold"])]=core.digest(data)
    validate_final_oof(oof,plan,plan_sha)
    identity={**identity,"phase":"final_raw_full_refit","final_plan_sha256":plan_sha,"crossfit_fold_sha256":fold_hashes}
    if core._check_checkpoint(out,identity):
        print("Verified existing assembled final raw",flush=True);return
    kind,blocks=core.SYSTEMS[system]
    val=dev or rows[:min(20,len(rows))]
    ff=core.fit_features([r["text"] for r in rows],[r["text"] for r in val],blocks)
    model=core.fit_linear(ff,[r["label"] for r in rows],C=C,kind=kind)
    art=core.write_model(out,model,ff,val)
    core.atomic_jsonl(out/"full_train_oof.jsonl",oof)
    names=["full_train_oof.jsonl","model_raw.json","background_raw.json","config.json","final_plan.json"]
    if dev:
        logits=core.predict_logits(model,ff.matrix("valid"))
        core.atomic_jsonl(out/"dev_raw.jsonl",[{"id":r["id"],"family_id":r["family_id"],"gold":r["label"],
             "logits":list(map(float,v)),"labels":list(core.LABELS),"system":system,"config_id":f"{system}-C{C:g}",
             "phase":"dev_raw"} for r,v in zip(dev,logits,strict=True)])
        names.append("dev_raw.jsonl")
    core.atomic_json(out/"config.json",{"identity":identity,"artifact":art,"config_id":f"{system}-C{C:g}"})
    core._complete(out,identity,names)
    print("Final raw refit complete; A3 may calibrate using full_train_oof.jsonl ONLY",flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",type=Path,default=Path("research/v5/data/intent_corpus.csv"))
    p.add_argument("--gate1-commit",required=True);p.add_argument("--corpus-sha256",required=True);p.add_argument("--protocol-sha256",required=True)
    p.add_argument("--selection-file",type=Path,default=Path("research/v5/configs/final_selection.json"))
    p.add_argument("--selection-commit",required=True);p.add_argument("--system",choices=core.SYSTEMS,required=True)
    p.add_argument("--C",type=float,choices=core.C_GRID,required=True);p.add_argument("--output",type=Path,required=True)
    mode=p.add_mutually_exclusive_group(required=True);mode.add_argument("--fold",type=int,choices=range(1,6));mode.add_argument("--assemble",action="store_true")
    a=p.parse_args()
    gate=core.check_gate(a.gate1_commit,a.input,a.corpus_sha256,a.protocol_sha256)
    selection=verify_selection(a.selection_file,a.selection_commit,a.system,a.C)
    identity={**gate,**selection,"source_sha256":{**core.source_identity(),Path(__file__).resolve().relative_to(core.ROOT).as_posix():core.digest(Path(__file__).read_bytes())},
              "environment":core.environment()}
    all_rows=core.load_rows(a.input);rows=[r for r in all_rows if r["split"]=="train"];dev=[r for r in all_rows if r["split"]=="dev"]
    plan=make_final_plan(rows);data=core.json_bytes(plan);plan_sha=core.digest(data)
    path=a.output/"final_plan.json"
    if path.exists() and path.read_bytes()!=data:raise ValueError("Final plan changed")
    core.atomic_bytes(path,data)
    if a.fold:
        run_fold(a.system,a.C,plan["folds"][a.fold-1],{r["id"]:r for r in rows},plan_sha,a.output,identity)
    else:assemble(a.system,a.C,plan,plan_sha,rows,dev,a.output,identity)

if __name__=="__main__":main()
