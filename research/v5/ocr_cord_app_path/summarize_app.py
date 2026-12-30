"""Aggregate only completed secondary browser-preprocessor CORD runs."""
from __future__ import annotations
import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np
from research.v5.ocr_cord.common import CONDITIONS, SEED
from research.v5.ocr_cord.summarize import STATUSES, REPLICATES, wilson, percentile
from research.v5.ocr_cord.dataset import file_sha
from .evaluate_app import ORDINALS, AMENDMENT_SHA, JS_SHA

def read_complete(path):
    meta=json.loads((path/"provenance.json").read_text())
    split=meta["split"]
    if (meta["secondary"]!="posthoc_browser_preprocess_api_only"
        or meta["amendment_sha256"]!=AMENDMENT_SHA or meta["frontend_js_sha256"]!=JS_SHA
        or split not in ("validation","test")):
        raise ValueError("Unexpected provenance")
    ordinals=ORDINALS if split=="validation" else tuple(range(100))
    ids=[f"cord-v2-{split}-{i:03d}" for i in ordinals]
    expected={(i,c) for i in ids for c in CONDITIONS}
    if meta["n_requested"]!=len(ids):raise ValueError("Wrong requested count")
    logs=[]
    for name in ("started.jsonl","rows.jsonl"):
        rows={}
        for line in (path/name).read_text().splitlines():
            row=json.loads(line);key=(row["id"],row["condition"])
            if key in rows:raise ValueError("Duplicate attempt")
            rows[key]=row
        if set(rows)!=expected:raise ValueError("Incomplete/extra/unknown units; full summary forbidden")
        logs.append(rows)
    starts,rows=logs
    for key,r in rows.items():
        if starts[key]["image_sha256"]!=r["image_sha256"]:
            raise ValueError("Attempt mismatch")
        expected_status=("excluded" if r["exclusion_reason"] else "empty" if r["pred"] is None
                         else "correct" if r["pred"]==r["gold"] else "wrong")
        if r["status"]!=expected_status:raise ValueError("Gold/outcome inconsistent")
        if r["error_kind"]=="app_rejected":
            if r["post_count"]!=0 or r["upload_sha256"] is not None or r["http_status"] is not None or r["pred"] is not None or r["app_reject_phase"] not in ("preview","scan"):
                raise ValueError("App rejection contract invalid")
        elif r["error_kind"]!="transform_error":
            if r["post_count"]!=1 or not r["upload_sha256"] or r["upload_bytes"]<=0 or r["upload_bytes"]>4*1024*1024:
                raise ValueError("Missing/invalid single upload")
    for ident in ids:
        for field in ("source_sha256","gold","exclusion_reason"):
            if len({rows[(ident,c)][field] for c in CONDITIONS})!=1:raise ValueError("Receipt identity differs by condition")
    eligible=[i for i in ids if rows[(i,CONDITIONS[0])]["status"]!="excluded"]
    if not eligible:raise ValueError("No eligible labels")
    matrix=np.asarray([[[(rows[(i,c)]["status"]==s) for s in STATUSES] for c in CONDITIONS] for i in eligible],dtype=np.int8)
    return meta,rows,ids,eligible,matrix

def summary(rows,ids,eligible,matrix,draws):
    n=len(eligible);out={}
    for j,c in enumerate(CONDITIONS):
        cohort=[r for (i,k),r in rows.items() if k==c]
        counts=matrix[:,j,:].sum(axis=0)
        errors=Counter(r["error_kind"] for r in cohort if r["error_kind"])
        phases=Counter(r["app_reject_phase"] for r in cohort if r["error_kind"]=="app_rejected")
        out[c]={"attempted":len(ids),"eligible":n,"excluded":len(ids)-n,
            "counts":{s:int(v) for s,v in zip(STATUSES,counts,strict=True)},
            "rates":{s:float(v/n) for s,v in zip(STATUSES,counts,strict=True)},
            "wilson95":{s:wilson(int(v),n) for s,v in zip(STATUSES,counts,strict=True)},
            "ordinary_empty_count":sum(r["status"]=="empty" and not r["error_kind"] for r in cohort),
            "error_empty_count":sum(r["status"]=="empty" and r["error_kind"] is not None for r in cohort),
            "app_rejected_count":errors.get("app_rejected",0),
            "eligible_app_rejected_count":sum(r["status"]=="empty" and r["error_kind"]=="app_rejected" for r in cohort),
            "app_rejected_phase_counts":dict(phases),"error_kind_counts":dict(errors)}
    counts=matrix.sum(axis=(0,1));sampled=matrix[draws].mean(axis=(1,2))
    errors=Counter(r["error_kind"] for r in rows.values() if r["error_kind"])
    out["combined"]={"attempted":len(ids)*5,"eligible":n*5,"excluded":(len(ids)-n)*5,
       "counts":{s:int(v) for s,v in zip(STATUSES,counts,strict=True)},
       "rates":{s:float(v/(n*5)) for s,v in zip(STATUSES,counts,strict=True)},
       "receipt_cluster_bootstrap95":{s:percentile(sampled[:,i]) for i,s in enumerate(STATUSES)},
       "ordinary_empty_count":sum(r["status"]=="empty" and not r["error_kind"] for r in rows.values()),
       "error_empty_count":sum(r["status"]=="empty" and r["error_kind"] is not None for r in rows.values()),
       "app_rejected_count":errors.get("app_rejected",0),
       "eligible_app_rejected_count":sum(r["status"]=="empty" and r["error_kind"]=="app_rejected" for r in rows.values()),
       "app_rejected_phase_counts":dict(Counter(r["app_reject_phase"] for r in rows.values() if r["error_kind"]=="app_rejected")),
       "error_kind_counts":dict(errors)}
    # No source hashes/rows printed; duplicate count only.
    hashes=[rows[(i,CONDITIONS[0])]["source_sha256"] for i in eligible]
    exclusions=Counter(rows[(i,CONDITIONS[0])]["exclusion_reason"] for i in ids if i not in eligible)
    return {"eligible_receipts":n,"excluded_receipts":dict(exclusions),"duplicate_source_sha_receipts":n-len(set(hashes)),"conditions":out}

def compare(base,cand,b,c,draws):
    for key in base:
        for field in ("source_sha256","image_sha256","gold","exclusion_reason","upload_sha256","upload_bytes","app_reject_phase","post_count"):
            if base[key][field]!=cand[key][field]:raise ValueError("Different frontend input/upload or eligibility")
    delta=c.astype(np.int8)-b.astype(np.int8);pairs={}
    for j,condition in enumerate(CONDITIONS):
        x=b[:,j,0];y=c[:,j,0]
        pairs[condition]={"candidate_minus_baseline":{s:float(v) for s,v in zip(STATUSES,delta[:,j,:].mean(axis=0),strict=True)},
             "paired_receipt_bootstrap95":{s:percentile(delta[draws,j,k].mean(axis=1)) for k,s in enumerate(STATUSES)},
             "baseline_only_correct":int(np.count_nonzero((x==1)&(y==0))),
             "candidate_only_correct":int(np.count_nonzero((x==0)&(y==1)))}
    pairs["combined"]={"candidate_minus_baseline":{s:float(v) for s,v in zip(STATUSES,delta.mean(axis=(0,1)),strict=True)},
         "paired_receipt_cluster_bootstrap95":{s:percentile(delta[draws,:,k].mean(axis=(1,2))) for k,s in enumerate(STATUSES)}}
    return pairs

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline",type=Path,required=True)
    p.add_argument("--candidate",type=Path)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    mb,brows,ids,eligible,b=read_complete(a.baseline)
    if mb["role"]!="baseline":raise ValueError("Wrong baseline role")
    if mb["split"]=="test" and not a.candidate:raise ValueError("Report secondary test only as full baseline + candidate pair")
    rng=np.random.default_rng(SEED);draws=rng.integers(0,len(eligible),size=(REPLICATES,len(eligible)))
    report={"scope":"POST-HOC secondary browser preprocessor -> same API price; not primary acceptance",
        "split":mb["split"],"baseline_provenance":mb,"baseline_journal_sha256":file_sha(a.baseline/"rows.jsonl"),
        "bootstrap":{"replicates":REPLICATES,"seed":SEED,"unit":"whole receipt/5 conditions"},
        "baseline":summary(brows,ids,eligible,b,draws)}
    if a.candidate:
        mc,crows,ci,ce,c=read_complete(a.candidate)
        if mc["role"]!="candidate" or ci!=ids or ce!=eligible or mb["split"]!="test":
            raise ValueError("Different split/receipt set")
        for key in ("dataset","dataset_revision","dataset_sha256","primary_protocol_commit","primary_protocol_sha256",
                "amendment_commit","amendment_sha256","environment","browser","frontend_js_sha256","privacy","frozen_candidate_commit","harness_sha256","harness_commit","summary_sha256","browser_install_receipt_sha256"):
            if mb[key]!=mc[key]:raise ValueError("Secondary provenance mismatch")
        report.update(candidate_provenance=mc,candidate_journal_sha256=file_sha(a.candidate/"rows.jsonl"),
            candidate=summary(crows,ci,ce,c,draws),paired=compare(brows,crows,b,c,draws))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open("x") as f:json.dump(report,f,allow_nan=False,indent=2);f.write("\n")
    print(json.dumps({"status":"complete","split":mb["split"],"eligible":len(eligible),"paired":bool(a.candidate)}))

if __name__=="__main__":main()

