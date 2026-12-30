"""Aggregate private CORD results and paired receipt-cluster bootstrap (no inference)."""
from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np

from .common import CONDITIONS,SEED
from .dataset import file_sha

STATUSES=("correct","empty","wrong")
REPLICATES=5000


def read_result(directory: Path) -> tuple[dict,dict]:
    metadata=json.loads((directory/"provenance.json").read_text())
    rows={}
    for line in (directory/"rows.jsonl").read_text().splitlines():
        row=json.loads(line); key=(row["id"],row["condition"])
        if key in rows:raise ValueError("Duplicate receipt condition")
        rows[key]=row
    expected={(f"cord-v2-test-{i:03d}",c) for i in range(100) for c in CONDITIONS}
    if set(rows)!=expected:raise ValueError("Expected all 500 receipt conditions")
    starts={}
    for line in (directory/"started.jsonl").read_text().splitlines():
        row=json.loads(line);key=(row["id"],row["condition"])
        if key in starts:raise ValueError("Duplicate journal key")
        starts[key]=row["image_sha256"]
    if set(starts)!=expected or any(rows[key]["image_sha256"]!=starts[key] for key in expected):
        raise ValueError("Attempt journal does not match completed rows")
    for ident in {k[0] for k in rows}:
        cohort=[rows[(ident,c)] for c in CONDITIONS]
        if len({r["source_sha256"] for r in cohort})!=1 or len({r["gold"] for r in cohort})!=1 or len({r["exclusion_reason"] for r in cohort})!=1:
            raise ValueError("Receipt gold/exclusion differs by condition")
        for r in cohort:
            expected_status="excluded" if r["exclusion_reason"] else "empty" if r["pred"] is None else "correct" if r["pred"]==r["gold"] else "wrong"
            if r["status"]!=expected_status:raise ValueError("Status inconsistent with gold/pred")
    return metadata,rows


def wilson(k:int,n:int)->list[float]|None:
    if not n:return None
    z=1.959963984540054;p=k/n;d=1+z*z/n
    center=(p+z*z/(2*n))/d
    rad=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [max(0.,center-rad),min(1.,center+rad)]


def as_matrix(rows:dict)->tuple[list[str],np.ndarray]:
    ids=[f"cord-v2-test-{i:03d}" for i in range(100)]
    eligible=[i for i in ids if rows[(i,CONDITIONS[0])]["status"]!="excluded"]
    if not eligible:raise ValueError("No eligible gold receipts")
    matrix=np.asarray([[[(rows[(i,c)]["status"]==s) for s in STATUSES] for c in CONDITIONS] for i in eligible],dtype=np.int8)
    return eligible,matrix


def percentile(samples:np.ndarray)->list[float]:
    return np.quantile(samples,[.025,.975]).tolist()


def summarize(rows:dict, draws:np.ndarray, matrix:np.ndarray)->dict:
    out={}
    n=len(matrix)
    for j,c in enumerate(CONDITIONS):
        counts=matrix[:,j,:].sum(axis=0)
        errors=Counter(r["error_kind"] for (ident,cond),r in rows.items() if cond==c and r["error_kind"])
        ordinary_empty=sum(r["status"]=="empty" and not r["error_kind"] for (ident,cond),r in rows.items() if cond==c)
        error_empty=sum(r["status"]=="empty" and r["error_kind"] is not None for (ident,cond),r in rows.items() if cond==c)
        out[c]={"attempted":100,"eligible":n,"excluded":100-n,
                "ordinary_empty_count":ordinary_empty,"error_empty_count":error_empty,
                "counts":{s:int(k) for s,k in zip(STATUSES,counts,strict=True)},
                "rates":{s:float(k/n) for s,k in zip(STATUSES,counts,strict=True)},
                "wilson95":{s:wilson(int(k),n) for s,k in zip(STATUSES,counts,strict=True)},
                "error_kind_counts":dict(errors)}
    sampled=matrix[draws].mean(axis=(1,2))
    pooled=matrix.mean(axis=(0,1))
    out["combined"]={"attempted":500,"eligible":n*5,"excluded":500-n*5,
                     "ordinary_empty_count":sum(r["status"]=="empty" and not r["error_kind"] for r in rows.values()),
                     "error_empty_count":sum(r["status"]=="empty" and r["error_kind"] is not None for r in rows.values()),
                     "counts":{s:int(k) for s,k in zip(STATUSES,matrix.sum(axis=(0,1)),strict=True)},
                     "rates":{s:float(k) for s,k in zip(STATUSES,pooled,strict=True)},
                     "receipt_cluster_bootstrap95":{s:percentile(sampled[:,j]) for j,s in enumerate(STATUSES)},
                     "error_kind_counts":dict(Counter(r["error_kind"] for r in rows.values() if r["error_kind"]))}
    exclusion=Counter(rows[(i,CONDITIONS[0])]["exclusion_reason"] for i in {k[0] for k in rows} if rows[(i,CONDITIONS[0])]["exclusion_reason"])
    source_hashes=[rows[(ident,CONDITIONS[0])]["source_sha256"] for ident in {k[0] for k in rows} if rows[(ident,CONDITIONS[0])]["status"]!="excluded"]
    return {"eligible_receipts":n,"excluded_receipts":dict(exclusion),
            "duplicate_source_sha_receipts":len(source_hashes)-len(set(source_hashes)),"conditions":out}


def compare(base:dict,cand:dict,b:np.ndarray,c:np.ndarray,draws:np.ndarray)->dict:
    for key in base:
        a,d=base[key],cand[key]
        for field in ("source_sha256","image_sha256","gold","exclusion_reason"):
            if a[field]!=d[field]:raise ValueError("Baseline/candidate receipt or transformation mismatch")
    delta=c.astype(np.int8)-b.astype(np.int8)
    pairs={}
    for j,condition in enumerate(CONDITIONS):
        a=b[:,j,0];d=c[:,j,0]
        pairs[condition]={"candidate_minus_baseline":{s:float(v) for s,v in zip(STATUSES,delta[:,j,:].mean(axis=0),strict=True)},
                          "paired_receipt_bootstrap95":{s:percentile(delta[draws,j,k].mean(axis=1)) for k,s in enumerate(STATUSES)},
                          "baseline_only_correct":int(np.count_nonzero((a==1)&(d==0))),
                          "candidate_only_correct":int(np.count_nonzero((a==0)&(d==1)))}
    pairs["combined"]={"candidate_minus_baseline":{s:float(v) for s,v in zip(STATUSES,delta.mean(axis=(0,1)),strict=True)},
                       "paired_receipt_cluster_bootstrap95":{s:percentile(delta[draws,:,k].mean(axis=(1,2))) for k,s in enumerate(STATUSES)}}
    wrong_nonincrease={cond:int(c[:,j,2].sum())<=int(b[:,j,2].sum()) for j,cond in enumerate(CONDITIONS)}
    return {"paired":pairs,"numeric_release_checks":{"original_correct_increase":int(c[:,0,0].sum())>int(b[:,0,0].sum()),
                "wrong_nonincrease_every_condition":wrong_nonincrease,
                "pass_numeric_only":int(c[:,0,0].sum())>int(b[:,0,0].sum()) and all(wrong_nonincrease.values()),
                "remaining":"Independent 280 synthetic regression 280/280 and full tests required; owner approval; no deploy here."}}


def main() -> None:
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline",type=Path,required=True)
    p.add_argument("--candidate",type=Path)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    mb,base=read_result(a.baseline)
    if mb["role"]!="baseline":raise ValueError("Wrong baseline provenance role")
    ids,b=as_matrix(base)
    rng=np.random.default_rng(SEED)
    draws=rng.integers(0,len(ids),size=(REPLICATES,len(ids)))
    report={"schema":1,"dataset":mb["dataset"],"dataset_revision":mb["dataset_revision"],
            "dataset_sha256":mb["dataset_sha256"],"protocol_commit":mb["protocol_commit"],"protocol_sha256":mb["protocol_sha256"],
            "bootstrap":{"replicates":REPLICATES,"seed":SEED,"unit":"whole receipt, 5 conditions together"},
            "baseline_provenance":mb,"baseline_rows_sha256":file_sha(a.baseline/"rows.jsonl"),"baseline":summarize(base,draws,b)}
    if a.candidate:
        mc,cand=read_result(a.candidate)
        if mc["role"]!="candidate":raise ValueError("Wrong candidate provenance role")
        ids_c,c=as_matrix(cand)
        if ids!=ids_c:raise ValueError("Different eligible test receipts")
        for key in ("dataset","dataset_revision","dataset_sha256","protocol_commit","protocol_sha256","environment"):
            if mb[key]!=mc[key]:raise ValueError("Baseline/candidate provenance differs")
        report.update(candidate_provenance=mc,candidate_rows_sha256=file_sha(a.candidate/"rows.jsonl"),
                      candidate=summarize(cand,draws,c),**compare(base,cand,b,c,draws))
    a.output.mkdir(parents=True,exist_ok=True)
    (a.output/"summary.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    with (a.output/"graph.csv").open("w",newline="",encoding="utf8") as f:
        writer=csv.writer(f);writer.writerow(["system","condition","eligible","correct","empty","wrong","error_count"])
        for system in ("baseline","candidate"):
            if system not in report:continue
            for condition,metrics in report[system]["conditions"].items():
                writer.writerow([system,condition,metrics["eligible"],*[metrics["counts"][s] for s in STATUSES],sum(metrics["error_kind_counts"].values())])
    print(json.dumps({"status":"completed","eligible_receipts":len(ids),"systems":[k for k in ("baseline","candidate") if k in report]}))


if __name__=="__main__":
    main()
