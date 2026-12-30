"""Aggregate the restored five primary OOF checkpoints; no model training."""
from __future__ import annotations
import argparse,csv,json
import math
from pathlib import Path
import numpy as np
from research.v5.src import train as core

SYSTEMS=("B0","B1","B2","L1")
STAGES=("B0_rules","B1_raw","B1_threshold","B1_v4_guard","B2_raw","L1_raw")

def metrics_mat(m):
    m=np.asarray(m,dtype=float)
    tp=np.diagonal(m,axis1=-2,axis2=-1)
    actual=m.sum(axis=-1);pred=m.sum(axis=-2)
    def frac(a,b):return np.divide(a,b,out=np.zeros_like(a,dtype=float),where=b!=0)
    precision=frac(tp,pred);recall=frac(tp,actual);f1=frac(2*tp,actual+pred)
    n=m.sum(axis=(-1,-2))
    fp=pred[...,1]-tp[...,1];nonexpense=n-actual[...,1]
    return {"accuracy":frac(tp.sum(axis=-1),n),"macro_f1":f1.mean(axis=-1),
            "mean_cost":frac((m*core.COST).sum(axis=(-1,-2)),n),
            "false_expense_rate":frac(fp,nonexpense),"precision":precision,"recall":recall,"f1":f1}

def interval(values):
    q=np.percentile(values,(2.5,97.5),axis=0)
    return q.tolist()

def wilson(k,n,z=1.959963984540054):
    if not n: return [None,None]
    p=k/n; den=1+z*z/n; center=(p+z*z/(2*n))/den
    rad=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return [max(0.,center-rad),min(1.,center+rad)]

def load_results(root):
    plan_bytes=(root/"fold_plan.json").read_bytes(); plan=json.loads(plan_bytes);plan_sha=core.digest(plan_bytes)
    if plan["seed"]!=core.SEED or len(plan["outer"])!=5:
        raise ValueError("Unexpected fold plan")
    expected=set(plan["id_family"]); by_system={}; hashes={"fold_plan.json":plan_sha}
    for system in SYSTEMS:
        records={}
        for p in plan["outer"]:
            n=p["fold"]; folder=root/system/f"outer_{n}"
            marker=json.loads((folder/"complete.json").read_bytes())
            if marker["identity"]["system"]!=system or marker["identity"]["fold"]!=n or marker["identity"]["plan_sha256"]!=plan_sha:
                raise ValueError("Wrong checkpoint identity")
            for name,h in marker["files"].items():
                if core.digest((folder/name).read_bytes())!=h:raise ValueError(f"Checkpoint hash changed: {folder/name}")
            path=folder/"outer_eval.jsonl"; data=path.read_bytes(); hashes[path.relative_to(root).as_posix()]=core.digest(data)
            rows=[json.loads(line) for line in data.splitlines()]
            if len(rows)!=len(p["eval_ids"]) or {r["id"] for r in rows}!=set(p["eval_ids"]):
                raise ValueError("ID partition mismatch")
            for r in rows:
                if r["id"] in records or r["family_id"]!=plan["id_family"][r["id"]] or r["outer_fold"]!=n or r["phase"]!="outer_eval" or r["fold_plan_sha256"]!=plan_sha or r["heldout_group_sha256"]!=p["heldout_group_sha256"] or r["train_group_sha256"]!=p["train_group_sha256"] or r["labels"]!=list(core.LABELS):
                    raise ValueError("OOF identity mismatch")
                records[r["id"]]=r
        if set(records)!=expected:raise ValueError("Missing or duplicate OOF ID")
        by_system[system]=records
    ids=sorted(expected); families=[plan["id_family"][i] for i in ids]
    raw={s:[by_system[s][i] for i in ids] for s in SYSTEMS};gold=[r["gold"] for r in raw["B0"]]
    if any([r["gold"] for r in rs]!=gold for rs in raw.values()):raise ValueError("Gold differs per system")
    predictions={"B0_rules":[r["prediction"] for r in raw["B0"]],
                 "B1_raw":[core.LABELS[i] for i in np.argmax([r["logits"] for r in raw["B1"]],axis=1)],
                 "B1_threshold":[r["threshold_prediction"] for r in raw["B1"]],
                 "B1_v4_guard":[r["prediction"] for r in raw["B1"]],
                 "B2_raw":[core.LABELS[i] for i in core.argmax([r["logits"] for r in raw["B2"]])],
                 "L1_raw":[core.LABELS[i] for i in core.argmax([r["logits"] for r in raw["L1"]])]}
    return plan_sha, hashes, ids, families, gold, predictions

def summarize(root):
    plan_sha,hashes,ids,families,gold,preds=load_results(root)
    groups=sorted(set(families)); group_index={g:i for i,g in enumerate(groups)}
    # Identical group resampling draws for every stage preserve paired comparison.
    weights=np.random.default_rng(core.SEED).multinomial(len(groups),np.full(len(groups),1./len(groups)),size=5000)
    report={"set":"V5 train grouped outer development OOF; not locked/deployment/user population",
            "n":len(ids),"n_families":len(groups),"labels":list(core.LABELS),"bootstrap":{"seed":core.SEED,"draws":5000,"unit":"family"},
            "fold_plan_sha256":plan_sha,"source_sha256":hashes,"systems":{},"paired_deltas":{}}
    draws={}
    for stage,labels in preds.items():
        mats=np.zeros((len(groups),3,3),dtype=np.int64)
        for fam,y,p in zip(families,gold,labels,strict=True):mats[group_index[fam],core.LABELS.index(y),core.LABELS.index(p)]+=1
        m=mats.sum(axis=0); boot=(weights@mats.reshape(len(groups),9)).reshape(-1,3,3)
        observed=metrics_mat(m); sampled=metrics_mat(boot); draws[stage]=sampled
        fp=int(m[:,1].sum()-m[1,1]);nonexpense=int(m.sum()-m[1,:].sum())
        report["systems"][stage]={"n":len(ids),"correct":int(np.trace(m)),"confusion":m.tolist(),"false_expense":fp,"nonexpense":nonexpense,
            "false_expense_wilson95":wilson(fp,nonexpense),"point":{k:v.tolist() for k,v in observed.items()},
            "cluster_ci95":{k:interval(v) for k,v in sampled.items()}}
    for a,b in [("B1_threshold","B1_raw"),("B1_v4_guard","B1_threshold"),("B2_raw","B1_raw"),("L1_raw","B1_raw"),("L1_raw","B2_raw")]:
        report["paired_deltas"][f"{a}_minus_{b}"]={k:{"point":report["systems"][a]["point"][k]-report["systems"][b]["point"][k],
             "cluster_ci95":interval(draws[a][k]-draws[b][k])} for k in ("macro_f1","mean_cost","false_expense_rate")}
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--root",type=Path,default=Path("research/v5/results/oof"));p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    core.atomic_json(a.output,summarize(a.root))
    print(f"Saved {a.output}; grouped 5000 paired bootstrap draws, no fit")
if __name__=="__main__":main()
