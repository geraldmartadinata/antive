"""Select a final refit C per architecture from five recorded inner grids only.

Coordinator decision D06: aggregate mean inner cost, then average macro-F1, then
smallest C. No outer metrics, calibrated HTTP outcomes, or locked rows enter.
Five overlapping outer-train inner OOF sets are a tuning diagnostic, not an
independent 6,000-row evaluation.
"""
from __future__ import annotations
import argparse
import csv
from hashlib import sha256
import io
import json
from math import fsum
from pathlib import Path

from research.v5.src.calibration import atomic_bytes, validate_plan
from research.v5.src.calibration_checkpoint import verify_checkpoint
from research.v5.src.eval_metrics import LABELS, COST, vectors

C_GRID=(0.1,0.5,1.,2.,5.,10.)


def inner_summary(grids):
    if len(grids)!=5:
        raise ValueError("Exactly five inner grids required")
    values={}
    for k,grid in enumerate(grids,1):
        if len(grid)!=len(C_GRID) or {row["C"] for row in grid}!=set(C_GRID):
            raise ValueError("Grid C values differ from frozen protocol")
        for row in grid:
            labels=tuple(row["labels"])
            if len(labels)!=3 or set(labels)!=set(LABELS):
                raise ValueError("Historic grid label order unknown")
            mat=row["confusion"]
            if len(mat)!=3 or any(len(r)!=3 or any(type(n) is not int or n<0 for n in r) for r in mat):
                raise ValueError("Invalid inner confusion")
            canonical=[mat[labels.index(g)][labels.index(a)] for g in LABELS for a in LABELS]
            n=sum(canonical)
            cost=sum(canonical[3*i+j]*COST[i][j] for i in range(3) for j in range(3))
            m=vectors(canonical)
            if (n!=row["n"] or n!=1200 or abs(cost/n-row["mean_cost"])>1e-12
                    or abs(m["macro_f1"]-row["macro_f1"])>1e-12):
                raise ValueError("Recorded inner grid metrics disagree with exact confusion")
            values.setdefault(row["C"],[]).append({"fold":k,"n":n,"cost_total":cost,
                                                  "mean_cost":cost/n,"macro_f1":m["macro_f1"]})
    result=[]
    for c in C_GRID:
        folds=values[c]
        count=sum(f["n"] for f in folds)
        total=sum(f["cost_total"] for f in folds)
        result.append({"C":c,"n_repeated_inner_rows":count,"cost_total":total,"mean_cost":total/count,
                       "mean_fold_macro_f1":fsum(f["macro_f1"] for f in folds)/len(folds),"folds":folds})
    best=min(result,key=lambda row:(row["cost_total"],-row["mean_fold_macro_f1"],row["C"]))
    return result,best["C"]


def select(raw_root,system,plan_path):
    plan=json.loads(plan_path.read_bytes());validate_plan(plan)
    grids=[];hashes=[]
    for k in range(1,6):
        source=raw_root/system/f"outer_{k}"
        marker=verify_checkpoint(source,plan_path,system,k)
        raw=(source/"grid.json").read_bytes()
        j=json.loads(raw)
        if j.get("selection_stage")!="inner_oof_raw_argmax" or j.get("config")!=marker["identity"]:
            raise ValueError("Grid is not the frozen inner raw selection stage")
        grids.append(j["grid"])
        hashes.append({"fold":k,"grid_sha256":sha256(raw).hexdigest(),"complete_sha256":sha256((source/"complete.json").read_bytes()).hexdigest()})
    summary,selected=inner_summary(grids)
    return {"schema":1,"system":system,"fold_plan_sha256":sha256(plan_path.read_bytes()).hexdigest(),
            "rule":"D06 mean inner cost, highest mean fold macro-F1, smallest C","grid":summary,"recommended_refit_C":selected,
            "source_hashes":hashes,"script_sha256":sha256(Path(__file__).read_bytes()).hexdigest(),
            "note":"Only inner OOF grids; repeated train partitions overlap. Per-architecture C recommendation, not architecture selection or held-out performance."}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--raw-root",required=True,type=Path);p.add_argument("--system",required=True,choices=("B2","L1","L2","L3"))
    p.add_argument("--plan",required=True,type=Path);p.add_argument("--output-dir",required=True,type=Path)
    args=p.parse_args()
    report=select(args.raw_root,args.system,args.plan)
    stem=args.output_dir/f"inner_grid_{args.system}"
    output=stem.with_suffix(".json")
    fields=("C","n_repeated_inner_rows","cost_total","mean_cost","mean_fold_macro_f1")
    out=io.StringIO(newline="")
    writer=csv.DictWriter(out,fieldnames=fields,lineterminator="\n");writer.writeheader()
    writer.writerows({k:v for k,v in row.items() if k in fields} for row in report["grid"])
    report["csv_sha256"]=sha256(out.getvalue().encode()).hexdigest()
    files={output:(json.dumps(report,indent=2,allow_nan=False)+"\n").encode(),stem.with_suffix(".csv"):out.getvalue().encode()}
    for path,raw in files.items():
        if path.exists() and path.read_bytes()!=raw:
            raise ValueError("Existing inner-grid checkpoint differs")
        if not path.exists():atomic_bytes(path,raw)
    print(json.dumps({"system":args.system,"recommended_refit_C":report["recommended_refit_C"],
                      "grid":[{k:v for k,v in row.items() if k in fields} for row in report["grid"]]}))


if __name__=="__main__":
    main()
