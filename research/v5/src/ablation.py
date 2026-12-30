"""M2.2 ablation, L2/L3 and nested family learning curve.

Default is plan-only (no model fit). Execute requires root's exact G1 commit,
corpus/protocol hashes, and a worktree containing those frozen bytes.
All model training is the single A1 train.run_fold implementation. Checkpoint
each outer fold, re-run only missing ones; summarize raw held-out logits.
"""
from __future__ import annotations

# Import shared train first: it fixes BLAS thread limits before importing NumPy.
from . import train as core
from .ablation_metrics import paired_report
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
import math
from pathlib import Path

import numpy as np
from sklearn.model_selection import StratifiedGroupKFold

BLOCK_IDS=tuple(range(5))
VARIANTS={"L2":("lr",(2,3,4)),"L3":("svm",BLOCK_IDS)}
VARIANTS.update({f"drop_{name}":("lr",tuple(j for j in BLOCK_IDS if j!=i)) for i,name in enumerate(core.BLOCKS)})
VARIANTS.update({f"only_{name}":("lr",(i,)) for i,name in enumerate(core.BLOCKS)})
FRACTIONS={"LC10":10,"LC25":25,"LC50":50}
VARIANTS.update({code:("lr",BLOCK_IDS) for code in FRACTIONS})


def _rank(fid,fold):
    return (hashlib.sha256(f"{core.SEED}|curve|{fold}|{fid}".encode()).digest(),fid)


def _subset_ids(part,by_id,percent):
    """Select a nested, label-stratified prefix of whole outer-train families."""
    if percent not in {10,25,50,100}:raise ValueError("Unexpected curve fraction")
    families=defaultdict(list)
    for rid in part["train_ids"]:
        r=by_id[rid];families[r["family_id"]].append(r)
    strata={label:[] for label in core.LABELS}
    for fid,rows in families.items():
        gold={r["label"] for r in rows}
        if len(gold)!=1:raise ValueError("Mixed-label family unsupported by locked study design")
        strata[next(iter(gold))].append(fid)
    wanted=set()
    for label,ids in strata.items():
        n=math.ceil(len(ids)*percent/100)
        if n<3:raise ValueError(f"Too few {label} families for nested 3-fold tuning")
        wanted.update(sorted(ids,key=lambda fid:_rank(fid,part["fold"]))[:n])
    return sorted(r["id"] for fid in wanted for r in families[fid])


def subset_partition(base,by_id,percent):
    if percent==100:return base
    subids=_subset_ids(base,by_id,percent)
    fit=[by_id[rid] for rid in subids]
    heldout=[by_id[rid] for rid in base["eval_ids"]]
    both=fit+heldout
    p=core._checked_partition(both,np.arange(len(fit)),np.arange(len(fit),len(both)),base["fold"])
    assert p["eval_ids"]==base["eval_ids"] and p["heldout_group_sha256"]==base["heldout_group_sha256"]
    assert set(p["train_ids"])<=set(base["train_ids"])
    gold=[r["label"] for r in fit];groups=[r["family_id"] for r in fit]
    cv=StratifiedGroupKFold(n_splits=3,shuffle=True,random_state=core.SEED)
    p["inner"]=[core._checked_partition(fit,a,b,i)
                for i,(a,b) in enumerate(cv.split(np.zeros(len(fit)),gold,groups),1)]
    counts=Counter(rid for ip in p["inner"] for rid in ip["eval_ids"])
    if set(counts)!=set(p["train_ids"]) or any(n!=1 for n in counts.values()):
        raise ValueError("Subset inner OOF is not a complete partition")
    return p


def make_plans(rows):
    base=core.make_fold_plan(rows)
    by_id={r["id"]:r for r in rows}
    curves={}
    for code,percent in FRACTIONS.items():
        curves[code]={"schema":1,"seed":core.SEED,"base_plan_sha256":core.digest(core.json_bytes(base)),
                      "method":"label-stratified seeded SHA256 family prefixes in outer training only",
                      "target_percent":percent,"inner_folds":3,
                      "outer":[subset_partition(p,by_id,percent) for p in base["outer"]]}
    for i,full in enumerate(base["outer"]):
        subsets=[set(curves[name]["outer"][i]["train_ids"]) for name in FRACTIONS]+[set(full["train_ids"])]
        if any(not a<b for a,b in zip(subsets,subsets[1:])):raise ValueError("Curve subsets not strictly nested")
    return base,curves


def _checkpoint_predictions(folder,system,plan,part,rows_by_id,gate):
    required={"outer_eval.jsonl","grid.json","model_raw.json","background_raw.json","inner_oof.jsonl"}
    marker=folder/"complete.json"
    if not marker.exists():return None
    done=json.loads(marker.read_bytes())
    if set(done["files"])!=required or any(
            not (folder/name).is_file() or core.digest((folder/name).read_bytes())!=digest
            for name,digest in done["files"].items()):
        raise ValueError(f"Corrupt checkpoint {folder}")
    plan_hash=core.digest(core.json_bytes(plan))
    identity=done["identity"]
    if any(identity.get(k)!=gate[k] for k in ("gate1_commit","corpus_sha256","protocol_sha256")):
        raise ValueError(f"Checkpoint differs from frozen gate: {folder}")
    if identity["plan_sha256"]!=plan_hash or identity["system"]!=system or identity["fold"]!=part["fold"]:
        raise ValueError(f"Checkpoint has wrong plan/system/fold: {folder}")
    grid=json.loads((folder/"grid.json").read_bytes())
    if grid["config"]!=identity:
        raise ValueError(f"Grid/checkpoint identity disagreement: {folder}")
    expected_kind,expected_blocks=(VARIANTS.get(system) or core.SYSTEMS[system])
    if identity["blocks"]!=list(expected_blocks) or identity["kind"]!=expected_kind or identity["c_grid"]!=list(core.C_GRID):
        raise ValueError(f"Unexpected model configuration: {folder}")
    values=[json.loads(line) for line in (folder/"outer_eval.jsonl").read_text(encoding="utf-8").splitlines()]
    expected=set(part["eval_ids"]); actual=[v["id"] for v in values]
    if len(actual)!=len(expected) or set(actual)!=expected:
        raise ValueError(f"OOF IDs mismatch: {folder}")
    logits=[]
    for v in values:
        r=rows_by_id[v["id"]]
        if (v["gold"]!=r["label"] or v["family_id"]!=r["family_id"] or
            v["system"]!=system or v["labels"]!=list(core.LABELS) or
            v["outer_fold"]!=part["fold"] or v["phase"]!="outer_eval" or
            v["fold_plan_sha256"]!=plan_hash or
            v["train_group_sha256"]!=part["train_group_sha256"] or
            v["heldout_group_sha256"]!=part["heldout_group_sha256"]):
            raise ValueError(f"OOF provenance mismatch: {folder}/{v['id']}")
        if len(v["logits"])!=3 or not all(math.isfinite(x) for x in v["logits"]):
            raise ValueError(f"Invalid logits: {folder}/{v['id']}")
        logits.append(v["logits"])
    predictions={rid:core.LABELS[int(idx)] for rid,idx in zip(actual,core.argmax(logits),strict=True)}
    meta={"outer_fold":part["fold"],"n_train":len(part["train_ids"]),
          "n_train_families":len(part["train_families"]),"n_eval":len(part["eval_ids"]),
          "n_eval_families":len(part["eval_families"]),"selected_C":grid["selected_C"],
          "checkpoint_sha256":core.digest(marker.read_bytes())}
    return predictions,meta


def summarize(rows,base,curves,out,reference_out,systems,identity,figure_dir):
    by_id={r["id"]:r for r in rows}
    selected=["L1"]+[s for s in systems if s!="L1"]
    predictions={}; metadata={};missing=[]
    for system in selected:
        plan=curves.get(system,base)
        directory=reference_out if system=="L1" else out
        meta=[];p={}
        for part in plan["outer"]:
            folder=directory/system/f"outer_{part['fold']}"
            result=_checkpoint_predictions(folder,system,plan,part,by_id,identity)
            if result is None:
                missing.append(f"{system}/outer_{part['fold']}")
                continue
            fold_p,fold_meta=result
            if set(p)&set(fold_p):raise ValueError("Overlapping outer predictions")
            p.update(fold_p);meta.append(fold_meta)
        if len(meta)==5 and set(p)==set(by_id):
            predictions[system]=p;metadata[system]=meta
    if "L1" not in predictions:
        core.atomic_json(out/"ablation_status.json",{"status":"INCOMPLETE_REFERENCE","missing":missing,"available":list(predictions)})
        print("Reference L1 incomplete; no paired metrics",flush=True)
        return
    # 100% is the exact L1 reference, never an extra fit or independent sample.
    predictions["LC100"]=predictions["L1"];metadata["LC100"]=metadata["L1"]
    report=paired_report(rows,predictions,reference="L1")
    report.update({"phase":"outer_oof_raw_argmax","set_name":"v5_train_grouped_oof",
                   "gate":identity,"missing_checkpoints":missing,"status":"COMPLETE" if not missing else "PARTIAL",
                   "folds":metadata,"C_grid":list(core.C_GRID),
                   "LC100_reuse":"exact L1 OOF predictions (not independent fit)",
                   "hypotheses":{"drop":"Removal may reduce performance if block is useful; with correlated blocks direction is empirical.",
                                 "only":"The sufficiency of one block must be measured after refitting.",
                                 "curve":"More families may improve OOF performance; no monotonicity assumed."}})
    core.atomic_json(out/"raw_ablation_results.json",report)
    common=("system","stage","n","n_families","macro_f1","f1_ci_low","f1_ci_high","delta_f1_vs_l1","delta_ci_low","delta_ci_high","false_expense","false_expense_rate","false_expense_ci_low","false_expense_ci_high","mean_train_rows","mean_train_families")
    def chart(s,record):
        m=record["metrics"];d=record["delta_vs_reference"]["macro_f1"]
        return dict(system=s,stage=report["phase"],n=report["n"],n_families=report["n_families"],
                    macro_f1=m["macro_f1"]["estimate"],f1_ci_low=m["macro_f1"]["ci95"][0],f1_ci_high=m["macro_f1"]["ci95"][1],
                    delta_f1_vs_l1=d["estimate"],delta_ci_low=d["ci95"][0],delta_ci_high=d["ci95"][1],
                    false_expense=m["false_expense_count"]["estimate"],false_expense_rate=m["false_expense_rate"]["estimate"],
                    false_expense_ci_low=m["false_expense_rate"]["ci95"][0],false_expense_ci_high=m["false_expense_rate"]["ci95"][1],
                    mean_train_rows=sum(x["n_train"] for x in metadata[s])/5,mean_train_families=sum(x["n_train_families"] for x in metadata[s])/5)
    def write_csv(path,rows,header):
        buf=io.StringIO(newline="");w=csv.DictWriter(buf,fieldnames=header,lineterminator="\n")
        w.writeheader();w.writerows(rows);core.atomic_bytes(path,buf.getvalue().encode())
    write_csv(figure_dir/"ablation_summary.csv",[chart(s,record) for s,record in report["systems"].items() if not s.startswith("LC")],common)
    fractions={**FRACTIONS,"LC100":100}
    write_csv(figure_dir/"learning_curve.csv",[{**chart(s,report["systems"][s]),"target_percent":fractions[s]}
        for s in ["LC10","LC25","LC50","LC100"] if s in report["systems"]],("target_percent",)+common)
    print(f"raw OOF report {report['status']}; systems={list(report['systems'])}; missing={missing}",flush=True)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--input",type=Path,default=Path("research/v5/data/intent_corpus.csv"))
    cli.add_argument("--gate1-commit")
    cli.add_argument("--corpus-sha256")
    cli.add_argument("--protocol-sha256")
    cli.add_argument("--output",type=Path,default=Path("research/v5/results/ablation"))
    cli.add_argument("--reference-output",type=Path,default=Path("research/v5/results/baselines"))
    cli.add_argument("--figure-dir",type=Path,default=Path("research/v5/figures"))
    cli.add_argument("--systems",default=",".join(VARIANTS))
    cli.add_argument("--outer-fold",type=int,choices=range(1,6))
    mode=cli.add_mutually_exclusive_group()
    mode.add_argument("--execute",action="store_true",help="Fit requested systems/folds only after exact G1")
    mode.add_argument("--summarize",action="store_true",help="Produce paired OOF report from finished checkpoints; fits nothing")
    args=cli.parse_args()
    systems=args.systems.split(",")
    if not systems or len(set(systems))!=len(systems) or any(s not in VARIANTS for s in systems):
        raise ValueError("Unknown or duplicate ablation system")
    # Plan-only path deliberately creates no files and no model state.
    all_rows=core.load_rows(args.input)
    rows=[r for r in all_rows if r["split"]=="train"]
    base,curves=make_plans(rows)
    hashes={name:core.digest(core.json_bytes(p)) for name,p in {"base":base,**curves}.items()}
    if not (args.execute or args.summarize):
        print(json.dumps({"status":"PLAN_ONLY_NO_FIT","n":len(rows),"n_families":len({r["family_id"] for r in rows}),
                          "plan_hashes":hashes,"variants":VARIANTS,
                          "curve_rows":{name:[len(p["train_ids"]) for p in plan["outer"]] for name,plan in curves.items()},
                          "outer_eval_rows":[len(p["eval_ids"]) for p in base["outer"]]},sort_keys=True))
        return
    if not all((args.gate1_commit,args.corpus_sha256,args.protocol_sha256)):
        raise ValueError("Explicit G1 commit and exact corpus/protocol SHA-256 required")
    gate=core.check_gate(args.gate1_commit,args.input,args.corpus_sha256,args.protocol_sha256)
    identity={**gate,"ablation_source_sha256":core.digest(Path(__file__).read_bytes()),
              "ablation_metrics_source_sha256":core.digest(Path(__file__).with_name("ablation_metrics.py").read_bytes())}
    for name,plan in {"base":base,**curves}.items():
        path=args.output/"plans"/f"{name}.json";data=core.json_bytes(plan)
        if path.exists() and path.read_bytes()!=data:raise ValueError("Existing plan mismatch; choose new output")
        core.atomic_bytes(path,data)
    if args.summarize:
        summarize(rows,base,curves,args.output,args.reference_output,systems,identity,args.figure_dir)
        return
    by_id={r["id"]:r for r in rows}
    counts={r["id"]:c for r,c in zip(rows,core.count_features([r["text"] for r in rows]),strict=True)}
    for system in systems:
        plan=curves.get(system,base)
        kind,blocks=VARIANTS[system]
        for part in plan["outer"]:
            if args.outer_fold and part["fold"]!=args.outer_fold:continue
            out=args.output/system/f"outer_{part['fold']}"
            core.run_fold(system,part,by_id,counts,hashes[system if system in curves else "base"],out,identity,blocks=blocks,kind=kind,c_grid=core.C_GRID)
            print(f"checkpoint {system}/outer_{part['fold']} complete",flush=True)

if __name__=="__main__":main()
